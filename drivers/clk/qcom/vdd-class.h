/* SPDX-License-Identifier: GPL-2.0-only */
/* Copyright (c) 2019-2021, The Linux Foundation. All rights reserved. */
#ifndef __QCOM_CLK_VDD_CLASS_H__
#define __QCOM_CLK_VDD_CLASS_H__

#include <linux/types.h>

struct device;
struct regulator;
struct clk_hw;

/* RPMh ARC corner votes, not physical regulator microvolt values. */
struct clk_vdd_class {
	const char *class_name;
	struct regulator *regulator;
	const int *vdd_uv;
	unsigned int *level_votes;
	unsigned int num_levels;
	unsigned int cur_level;
	bool proxy_voted;
	bool bypass;
};

struct clk_vdd_class_data {
	struct clk_vdd_class *vdd_class;
	struct clk_vdd_class **vdd_classes;
	unsigned long *rate_max;
	unsigned int num_rate_max;
	unsigned int vdd_level;
	unsigned int num_vdd_classes;
};

#define DEFINE_VDD_REGULATOR(_name, _num_levels, _vdd_uv) \
	struct clk_vdd_class _name = { \
		.class_name = #_name, \
		.vdd_uv = _vdd_uv, \
		.level_votes = (unsigned int [_num_levels]) {}, \
		.num_levels = _num_levels, \
	}

int clk_find_vdd_level(struct clk_hw *hw, struct clk_vdd_class_data *data,
		       unsigned long rate);
int clk_vote_vdd_level(struct clk_vdd_class_data *data, unsigned int level);
void clk_unvote_vdd_level(struct clk_vdd_class_data *data, unsigned int level);
int devm_clk_vdd_init(struct device *dev, struct clk_vdd_class **classes,
		      unsigned int count);
void clk_vdd_unvote_proxy(struct device *dev, struct clk_vdd_class **classes,
			 unsigned int count);
#endif
