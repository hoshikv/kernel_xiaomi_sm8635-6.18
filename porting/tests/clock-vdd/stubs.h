/* SPDX-License-Identifier: GPL-2.0-only */
/* Userspace substitutes only; production helpers are compiled by run.py. */

#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>
#include <errno.h>
#define EXPORT_SYMBOL_GPL(x)
#define DEFINE_MUTEX(x) int x
#define mutex_lock(x) ((void)(x))
#define mutex_unlock(x) ((void)(x))
#define WARN_ON(x) (!!(x))
#define DIV_ROUND_CLOSEST(x, d) (((x) + ((d) / 2)) / (d))
#define pr_err(...) ((void)0)
#define pr_warn(...) ((void)0)
#define dev_err(...) ((void)0)
#define GFP_KERNEL 0
#define EPROBE_DEFER 517
#define IS_ERR(p) ((intptr_t)(p) < 0)
#define PTR_ERR(p) ((int)(intptr_t)(p))
#define ERR_PTR(n) ((void *)(intptr_t)(n))
#define container_of(p, t, m) ((t *)((char *)(p) - offsetof(t, m)))
struct device_node {
	const char *compatible;
	struct device_node *parent;
};
struct device {
	struct device_node *of_node;
};
struct clk_hw {
	const char *name;
	unsigned long rate;
	bool prepared;
};
struct regulator {
	int voltage, enabled, fail_voltage;
	bool fail_enable, fail_disable;
};
static struct regulator regs[2];
static int regulator_get_calls, fail_get_index = -1;
static bool wrong_provider, missing_supply;
static struct device_node provider = { "qcom,rpmh-arc-regulator", 0 };
static struct device_node physical = { "regulator-fixed", 0 };
static struct device_node supply = { 0, &provider };
static void (*release_action)(void *);
static void *release_arg;
static int regulator_set_voltage(struct regulator *r, int min, int max)
{
	if (r->fail_voltage == min) {
		r->fail_voltage = -1;
		return -EIO;
	}
	r->voltage = min;
	return 0;
}
static int regulator_enable(struct regulator *r)
{
	if (r->fail_enable)
		return -EIO;
	r->enabled++;
	return 0;
}
static int regulator_disable(struct regulator *r)
{
	if (r->fail_disable)
		return -EIO;
	r->enabled--;
	assert(r->enabled >= 0);
	return 0;
}
static const char *clk_hw_get_name(struct clk_hw *h)
{
	return h->name;
}
static unsigned long clk_hw_get_rate(struct clk_hw *h)
{
	return h->rate;
}
static bool clk_hw_is_prepared(struct clk_hw *h)
{
	return h->prepared;
}
static struct device_node *of_parse_phandle(struct device_node *n,
					    const char *p, int i)
{
	return missing_supply ? NULL : &supply;
}
static struct device_node *of_get_parent(struct device_node *n)
{
	return wrong_provider ? &physical : n->parent;
}
static bool of_device_is_compatible(struct device_node *n, const char *c)
{
	return n && n->compatible && strcmp(n->compatible, c) == 0;
}
static void of_node_put(struct device_node *n)
{
}
static int dev_err_probe(struct device *d, int e, const char *fmt, ...)
{
	return e;
}
static void *allocations[32];
static unsigned int allocation_count;
static void *devm_kzalloc(struct device *d, size_t n, int g)
{
	assert(allocation_count < 32);
	return allocations[allocation_count++] = calloc(1, n);
}
static struct regulator *devm_regulator_get_optional(struct device *d,
						     const char *n)
{
	int i = regulator_get_calls++;
	if (i == fail_get_index)
		return ERR_PTR(-EPROBE_DEFER);
	return &regs[i];
}
static int devm_add_action_or_reset(struct device *d, void (*f)(void *),
				    void *arg)
{
	release_action = f;
	release_arg = arg;
	return 0;
}
