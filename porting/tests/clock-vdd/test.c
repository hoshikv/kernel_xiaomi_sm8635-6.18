/* SPDX-License-Identifier: GPL-2.0-only */
/* Exercises production source included by run.py, with mocked regulators. */

static const int corners[] = { 0, 48, 128, 384 };
static DEFINE_VDD_REGULATOR(cx, 4, corners);
static DEFINE_VDD_REGULATOR(mx, 4, corners);
static struct clk_vdd_class *rails[] = { &cx, &mx };
static unsigned long rates[] = { 0, 100000000, 200000000, 300000000 };
static void reset_test(void)
{
	memset(regs, 0, sizeof(regs));
	regs[0].fail_voltage = regs[1].fail_voltage = -1;
	memset(cx.level_votes, 0, 4 * sizeof(unsigned int));
	memset(mx.level_votes, 0, 4 * sizeof(unsigned int));
	cx.cur_level = mx.cur_level = 0;
	cx.proxy_voted = mx.proxy_voted = false;
	cx.regulator = &regs[0];
	mx.regulator = &regs[1];
	regulator_get_calls = 0;
	fail_get_index = -1;
	wrong_provider = false;
	missing_supply = false;
	release_action = NULL;
	release_arg = NULL;
}
static void check_level(struct clk_regmap *c, int l)
{
	assert(c->vdd_data.vdd_level == l);
	assert(cx.cur_level == l);
	assert(mx.cur_level == l);
	assert(regs[0].voltage == corners[l]);
	assert(regs[1].voltage == corners[l]);
}
int main(void)
{
	struct clk_regmap c = { .hw = { .name = "test", .rate = 100000000 },
				.vdd_data = { .vdd_classes = rails,
					      .num_vdd_classes = 2,
					      .rate_max = rates,
					      .num_rate_max = 4 } };
	struct device dev = { .of_node = &provider };
	reset_test();
	assert(!clk_prepare_regmap(&c.hw));
	c.hw.prepared = true;
	check_level(&c, 1);
	/* Independent clock vote on the same rails must aggregate to the maximum. */
	assert(!clk_vote_vdd_level(&c.vdd_data, 2));
	assert(cx.cur_level == 2 && mx.cur_level == 2);
	clk_unvote_vdd_level(&c.vdd_data, 2);
	check_level(&c, 1);
	assert(!clk_pre_change_regmap(&c.hw, 100000000, 300000000));
	check_level(&c, 3);
	assert(!clk_post_change_regmap(&c.hw, 100000000, 300000000));
	check_level(&c, 3);
	assert(!clk_pre_change_regmap(&c.hw, 300000000, 100000000));
	check_level(&c, 3);
	assert(!clk_post_change_regmap(&c.hw, 300000000, 100000000));
	check_level(&c, 1);
	regs[1].fail_voltage = 384;
	assert(clk_pre_change_regmap(&c.hw, 100000000, 300000000) == -EIO);
	check_level(&c, 1);
	assert(cx.level_votes[3] == 0 && mx.level_votes[3] == 0);
	assert(!clk_pre_change_regmap(&c.hw, 100000000, 300000000));
	check_level(&c, 3);
	regs[1].fail_voltage = 48;
	regs[0].fail_voltage = 384;
	assert(!clk_post_change_regmap(&c.hw, 300000000, 100000000));
	assert(c.vdd_data.vdd_level == 1 && cx.cur_level == 1 &&
	       mx.cur_level == 3);
	assert(cx.level_votes[1] == 1 && mx.level_votes[1] == 1 &&
	       mx.level_votes[3] == 1);
	/* Lowering failure kept a redundant MX vote. Next increase must still raise CX. */
	regs[0].fail_voltage = -1;
	assert(!clk_pre_change_regmap(&c.hw, 100000000, 200000000));
	assert(c.vdd_data.vdd_level == 2 && cx.cur_level == 2 &&
	       mx.cur_level == 3);
	/* Clear the intentionally leaked safety vote only to isolate later scenarios. */
	assert(!clk_vote_vdd_class(&mx, 3, false));
	assert(!clk_post_change_regmap(&c.hw, 200000000, 100000000));
	check_level(&c, 1);
	assert(!clk_pre_change_regmap(&c.hw, 100000000, 300000000));
	/* set_rate failed; CCF's post callback receives the unchanged actual rate. */
	assert(!clk_post_change_regmap(&c.hw, 100000000, 100000000));
	check_level(&c, 1);
	/* An aborted CCF subtree change has no post callback: retain a safe high vote. */
	assert(!clk_pre_change_regmap(&c.hw, 100000000, 300000000));
	check_level(&c, 3);
	clk_unprepare_regmap(&c.hw);
	c.hw.prepared = false;
	assert(cx.cur_level == 0 && mx.cur_level == 0);
	assert(!clk_pre_change_regmap(&c.hw, 100000000, 300000000));
	assert(cx.cur_level == 0 && mx.cur_level == 0);
	/* First prepare rechecks actual hardware, not an unprepared cached request. */
	assert(!clk_prepare_regmap(&c.hw));
	c.hw.prepared = true;
	check_level(&c, 1);
	assert(clk_pre_change_regmap(&c.hw, 100000000, 300001000) == -EINVAL);
	check_level(&c, 1);
	assert(clk_vote_vdd_level(&c.vdd_data, 4) == -EINVAL);
	check_level(&c, 1);
	clk_unprepare_regmap(&c.hw);
	c.hw.prepared = false;
	reset_test();
	regs[0].fail_enable = true;
	assert(clk_vote_vdd_level(&c.vdd_data, 2) == -EIO);
	assert(!cx.cur_level && !cx.level_votes[2] && !mx.level_votes[2]);
	reset_test();
	missing_supply = true;
	assert(devm_clk_vdd_init(&dev, rails, 2) == -ENODEV);
	assert(regulator_get_calls == 0);
	reset_test();
	wrong_provider = true;
	assert(devm_clk_vdd_init(&dev, rails, 2) == -EINVAL);
	assert(regulator_get_calls == 0);
	reset_test();
	fail_get_index = 1;
	assert(devm_clk_vdd_init(&dev, rails, 2) == -EPROBE_DEFER);
	assert(cx.regulator == NULL);
	reset_test();
	assert(!devm_clk_vdd_init(&dev, rails, 2));
	assert(cx.proxy_voted && mx.proxy_voted);
	assert(cx.cur_level == 3 && mx.cur_level == 3);
	clk_vdd_unvote_proxy(&dev, rails, 2);
	assert(!cx.cur_level && !mx.cur_level);
	assert(!cx.proxy_voted && !mx.proxy_voted);
	clk_vdd_unvote_proxy(&dev, rails, 2);
	assert(!cx.cur_level && !mx.cur_level);
	release_action(release_arg);
	assert(cx.regulator == NULL && mx.regulator == NULL);
	for (unsigned int i = 0; i < allocation_count; i++)
		free(allocations[i]);
	puts("PASS: actual VDD helper/callback source; mock transition, aggregation, provider and rollback checks (no hardware validation)");
	return 0;
}
