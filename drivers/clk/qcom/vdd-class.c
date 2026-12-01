// SPDX-License-Identifier: GPL-2.0-only
/* Copyright (c) 2019-2021, The Linux Foundation. All rights reserved. */

#include <linux/clk-provider.h>
#include <linux/device.h>
#include <linux/err.h>
#include <linux/export.h>
#include <linux/kernel.h>
#include <linux/mutex.h>
#include <linux/of.h>
#include <linux/regulator/consumer.h>
#include <linux/slab.h>

#include "vdd-class.h"

static DEFINE_MUTEX(vdd_lock);

struct clk_vdd_controller {
	struct device *dev;
	struct clk_vdd_class **classes;
	unsigned int count;
};

/* Called with vdd_lock held; failed transitions retain the old vote. */
static int clk_aggregate_vdd(struct clk_vdd_class *vdd)
{
	unsigned int old = vdd->cur_level;
	unsigned int level;
	int ret;

	for (level = vdd->num_levels - 1; level; level--)
		if (vdd->level_votes[level])
			break;

	if (level == old)
		return 0;

	ret = regulator_set_voltage(vdd->regulator, vdd->vdd_uv[level], INT_MAX);
	if (ret)
		return ret;

	if (!old)
		ret = regulator_enable(vdd->regulator);
	else if (!level)
		ret = regulator_disable(vdd->regulator);

	if (ret) {
		regulator_set_voltage(vdd->regulator, vdd->vdd_uv[old], INT_MAX);
		return ret;
	}

	vdd->cur_level = level;
	return 0;
}

static int clk_vote_vdd_class(struct clk_vdd_class *vdd, unsigned int level,
			      bool vote)
{
	int ret;

	if (vdd->bypass)
		return 0;

	if (level >= vdd->num_levels || !vdd->regulator)
		return -EINVAL;

	mutex_lock(&vdd_lock);
	if (!vote && WARN_ON(!vdd->level_votes[level])) {
		ret = -EINVAL;
		goto out;
	}
	if (vote)
		vdd->level_votes[level]++;
	else
		vdd->level_votes[level]--;

	ret = clk_aggregate_vdd(vdd);
	if (ret) {
		if (vote)
			vdd->level_votes[level]--;
		else
			vdd->level_votes[level]++;
	}
out:
	mutex_unlock(&vdd_lock);
	return ret;
}

/*
 * Failed releases keep their old vote. Trying to restore a partially lowered
 * multi-rail vote could itself fail to raise a rail. Retaining a redundant high
 * vote is safe and avoids treating that partial rollback as a cached high vote.
 */
static void clk_release_vdd_class(struct clk_vdd_class *vdd, unsigned int level)
{
	int ret = clk_vote_vdd_class(vdd, level, false);

	if (ret)
		pr_warn("%s: retaining level %u vote after release error: %d\n",
			vdd->class_name, level, ret);
}

int clk_vote_vdd_level(struct clk_vdd_class_data *data, unsigned int level)
{
	int i, ret;

	for (i = 0; i < data->num_vdd_classes; i++) {
		ret = clk_vote_vdd_class(data->vdd_classes[i], level, true);
		if (ret)
			goto rollback;
	}
	if (data->vdd_class) {
		ret = clk_vote_vdd_class(data->vdd_class, level, true);
		if (ret)
			goto rollback;
	}
	return 0;

rollback:
	while (--i >= 0)
		clk_release_vdd_class(data->vdd_classes[i], level);
	return ret;
}
EXPORT_SYMBOL_GPL(clk_vote_vdd_level);

void clk_unvote_vdd_level(struct clk_vdd_class_data *data, unsigned int level)
{
	unsigned int i;

	for (i = 0; i < data->num_vdd_classes; i++)
		clk_release_vdd_class(data->vdd_classes[i], level);
	if (data->vdd_class)
		clk_release_vdd_class(data->vdd_class, level);
}
EXPORT_SYMBOL_GPL(clk_unvote_vdd_level);

int clk_find_vdd_level(struct clk_hw *hw, struct clk_vdd_class_data *data,
		       unsigned long rate)
{
	unsigned int level;

	/* Preserve downstream's kHz tolerance for fractional PLL rounding. */
	for (level = 1; level < data->num_rate_max; level++)
		if (data->rate_max[level] &&
		    DIV_ROUND_CLOSEST(rate, 1000) <=
		    DIV_ROUND_CLOSEST(data->rate_max[level], 1000))
			return level;

	pr_err("%s: rate %lu exceeds the voltage table\n", clk_hw_get_name(hw), rate);
	return -EINVAL;
}
EXPORT_SYMBOL_GPL(clk_find_vdd_level);

void clk_vdd_unvote_proxy(struct device *dev, struct clk_vdd_class **classes,
			 unsigned int count)
{
	unsigned int i;
	int ret;

	for (i = 0; i < count; i++) {
		struct clk_vdd_class *vdd = classes[i];

		if (!vdd->proxy_voted)
			continue;
		ret = clk_vote_vdd_class(vdd, vdd->num_levels - 1, false);
		if (ret)
			dev_err(dev, "%s: proxy unvote failed: %d\n", vdd->class_name, ret);
		else
			vdd->proxy_voted = false;
	}
}
EXPORT_SYMBOL_GPL(clk_vdd_unvote_proxy);

static void clk_vdd_release(void *arg)
{
	struct clk_vdd_controller *controller = arg;
	unsigned int i;

	clk_vdd_unvote_proxy(controller->dev, controller->classes, controller->count);
	for (i = 0; i < controller->count; i++) {
		struct clk_vdd_class *vdd = controller->classes[i];

		/* Clock devices have already been unregistered by devres. */
		if (vdd->cur_level)
			regulator_disable(vdd->regulator);
		regulator_set_voltage(vdd->regulator, 0, INT_MAX);
		memset(vdd->level_votes, 0, sizeof(*vdd->level_votes) * vdd->num_levels);
		vdd->cur_level = 0;
		vdd->proxy_voted = false;
		vdd->regulator = NULL;
	}
}

/* Corner values must never be submitted as microvolts to a physical rail. */
static int clk_vdd_validate_supply(struct device *dev, const char *name)
{
	struct device_node *supply, *parent;
	char property[48];
	bool valid;

	snprintf(property, sizeof(property), "%s-supply", name);
	supply = of_parse_phandle(dev->of_node, property, 0);
	if (!supply)
		return dev_err_probe(dev, -ENODEV, "%s is required\n", property);
	parent = of_get_parent(supply);
	valid = of_device_is_compatible(parent, "qcom,rpmh-arc-regulator");
	of_node_put(parent);
	of_node_put(supply);
	if (!valid)
		return dev_err_probe(dev, -EINVAL, "%s requires an RPMh ARC corner provider\n",
				     property);
	return 0;
}

int devm_clk_vdd_init(struct device *dev, struct clk_vdd_class **classes,
		      unsigned int count)
{
	struct clk_vdd_controller *controller;
	bool has_legacy_supply = false;
	unsigned int i;
	int ret;

	for (i = 0; i < count; i++) {
		char property[48];

		snprintf(property, sizeof(property), "%s-supply", classes[i]->class_name);
		if (of_property_present(dev->of_node, property)) {
			has_legacy_supply = true;
			break;
		}
	}

	/*
	 * Upstream-style device trees express CX/MX corner requirements via
	 * RPMhPD power-domains instead of downstream qcom,rpmh-arc-regulator
	 * supplies. Bypass legacy ARC regulator voting in that mode.
	 */
	if (!has_legacy_supply && of_property_present(dev->of_node, "power-domains")) {
		for (i = 0; i < count; i++) {
			classes[i]->regulator = NULL;
			classes[i]->proxy_voted = false;
			classes[i]->bypass = true;
		}
		dev_info(dev, "using power-domains; bypassing legacy ARC regulator votes\n");
		return 0;
	}

	controller = devm_kzalloc(dev, sizeof(*controller), GFP_KERNEL);
	if (!controller)
		return -ENOMEM;
	controller->dev = dev;
	controller->classes = classes;

	/* Validate all suppliers before acquiring any persistent handles. */
	for (i = 0; i < count; i++) {
		ret = clk_vdd_validate_supply(dev, classes[i]->class_name);
		if (ret)
			return ret;
	}

	/* Optional-get rejects dummy supplies; the rails are mandatory here. */
	for (i = 0; i < count; i++) {
		struct regulator *regulator;

		regulator = devm_regulator_get_optional(dev, classes[i]->class_name);
		if (IS_ERR(regulator)) {
			ret = dev_err_probe(dev, PTR_ERR(regulator), "%s supply required\n",
					    classes[i]->class_name);
			while (i)
				classes[--i]->regulator = NULL;
			return ret;
		}
		classes[i]->regulator = regulator;
		controller->count++;
	}

	/* Registered before the clocks: cleanup runs after clock unregister. */
	ret = devm_add_action_or_reset(dev, clk_vdd_release, controller);
	if (ret)
		return ret;

	for (i = 0; i < count; i++) {
		struct clk_vdd_class *vdd = classes[i];

		ret = clk_vote_vdd_class(vdd, vdd->num_levels - 1, true);
		if (ret)
			return dev_err_probe(dev, ret, "%s proxy vote failed\n", vdd->class_name);
		vdd->proxy_voted = true;
	}
	return 0;
}
EXPORT_SYMBOL_GPL(devm_clk_vdd_init);
