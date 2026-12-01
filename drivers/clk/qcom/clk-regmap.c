// SPDX-License-Identifier: GPL-2.0
/*
 * Copyright (c) 2014, The Linux Foundation. All rights reserved.
 */

#include <linux/device.h>
#include <linux/clk-provider.h>
#include <linux/regmap.h>
#include <linux/export.h>

#include "clk-regmap.h"

/**
 * clk_is_enabled_regmap - standard is_enabled() for regmap users
 *
 * @hw: clk to operate on
 *
 * Clocks that use regmap for their register I/O can set the
 * enable_reg and enable_mask fields in their struct clk_regmap and then use
 * this as their is_enabled operation, saving some code.
 */
int clk_is_enabled_regmap(struct clk_hw *hw)
{
	struct clk_regmap *rclk = to_clk_regmap(hw);
	unsigned int val;
	int ret;

	ret = regmap_read(rclk->regmap, rclk->enable_reg, &val);
	if (ret != 0)
		return ret;

	if (rclk->enable_is_inverted)
		return (val & rclk->enable_mask) == 0;
	else
		return (val & rclk->enable_mask) != 0;
}
EXPORT_SYMBOL_GPL(clk_is_enabled_regmap);

/**
 * clk_enable_regmap - standard enable() for regmap users
 *
 * @hw: clk to operate on
 *
 * Clocks that use regmap for their register I/O can set the
 * enable_reg and enable_mask fields in their struct clk_regmap and then use
 * this as their enable() operation, saving some code.
 */
int clk_enable_regmap(struct clk_hw *hw)
{
	struct clk_regmap *rclk = to_clk_regmap(hw);
	unsigned int val;

	if (rclk->enable_is_inverted)
		val = 0;
	else
		val = rclk->enable_mask;

	return regmap_update_bits(rclk->regmap, rclk->enable_reg,
				  rclk->enable_mask, val);
}
EXPORT_SYMBOL_GPL(clk_enable_regmap);

/**
 * clk_disable_regmap - standard disable() for regmap users
 *
 * @hw: clk to operate on
 *
 * Clocks that use regmap for their register I/O can set the
 * enable_reg and enable_mask fields in their struct clk_regmap and then use
 * this as their disable() operation, saving some code.
 */
void clk_disable_regmap(struct clk_hw *hw)
{
	struct clk_regmap *rclk = to_clk_regmap(hw);
	unsigned int val;

	if (rclk->enable_is_inverted)
		val = rclk->enable_mask;
	else
		val = 0;

	regmap_update_bits(rclk->regmap, rclk->enable_reg, rclk->enable_mask,
			   val);
}
EXPORT_SYMBOL_GPL(clk_disable_regmap);


/* The CCF prepare lock serializes each clock's cached level and vote. */
int clk_prepare_regmap(struct clk_hw *hw)
{
	struct clk_vdd_class_data *data = &to_clk_regmap(hw)->vdd_data;
	int level, ret;

	if (!data->rate_max)
		return 0;
	level = clk_find_vdd_level(hw, data, clk_hw_get_rate(hw));
	if (level < 0)
		return level;
	ret = clk_vote_vdd_level(data, level);
	if (!ret)
		data->vdd_level = level;
	return ret;
}
EXPORT_SYMBOL_GPL(clk_prepare_regmap);

void clk_unprepare_regmap(struct clk_hw *hw)
{
	struct clk_vdd_class_data *data = &to_clk_regmap(hw)->vdd_data;

	if (data->rate_max)
		clk_unvote_vdd_level(data, data->vdd_level);
}
EXPORT_SYMBOL_GPL(clk_unprepare_regmap);

static int clk_change_vdd_level(struct clk_hw *hw, unsigned long rate, bool pre)
{
	struct clk_vdd_class_data *data = &to_clk_regmap(hw)->vdd_data;
	int level, ret;

	if (!data->rate_max)
		return 0;
	level = clk_find_vdd_level(hw, data, rate);
	if (level < 0)
		return level;
	if ((pre && level <= data->vdd_level) || (!pre && level >= data->vdd_level))
		return 0;
	if (clk_hw_is_prepared(hw)) {
		/* Raise the new vote before releasing the old one. */
		ret = clk_vote_vdd_level(data, level);
		if (ret)
			return ret;
		/* Failed releases retain a redundant high vote, never undervolt. */
		clk_unvote_vdd_level(data, data->vdd_level);
	}
	data->vdd_level = level;
	return 0;
}

int clk_pre_change_regmap(struct clk_hw *hw, unsigned long old_rate,
			  unsigned long new_rate)
{
	return clk_change_vdd_level(hw, new_rate, true);
}
EXPORT_SYMBOL_GPL(clk_pre_change_regmap);

int clk_post_change_regmap(struct clk_hw *hw, unsigned long old_rate,
			   unsigned long new_rate)
{
	return clk_change_vdd_level(hw, new_rate, false);
}
EXPORT_SYMBOL_GPL(clk_post_change_regmap);

/**
 * devm_clk_register_regmap - register a clk_regmap clock
 *
 * @dev: reference to the caller's device
 * @rclk: clk to operate on
 *
 * Clocks that use regmap for their register I/O should register their
 * clk_regmap struct via this function so that the regmap is initialized
 * and so that the clock is registered with the common clock framework.
 */
int devm_clk_register_regmap(struct device *dev, struct clk_regmap *rclk)
{
	if (dev && dev_get_regmap(dev, NULL))
		rclk->regmap = dev_get_regmap(dev, NULL);
	else if (dev && dev->parent)
		rclk->regmap = dev_get_regmap(dev->parent, NULL);

	return devm_clk_hw_register(dev, &rclk->hw);
}
EXPORT_SYMBOL_GPL(devm_clk_register_regmap);
