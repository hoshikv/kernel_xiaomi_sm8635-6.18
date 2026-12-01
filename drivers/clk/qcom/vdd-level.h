/* SPDX-License-Identifier: GPL-2.0-only */
/* Copyright (c) 2019-2021, The Linux Foundation. All rights reserved. */
/* Copyright (c) 2022-2023, 2025, Qualcomm Innovation Center, Inc. All rights reserved. */

#ifndef __DRIVERS_CLK_QCOM_VDD_LEVEL_H
#define __DRIVERS_CLK_QCOM_VDD_LEVEL_H

/* RPMh ARC performance levels from the pinned Cliffs regulator ABI.
 * These are corner levels, not microvolts; a corner-aware provider is required.
 */

enum vdd_levels {
	VDD_NONE,
	VDD_MIN,		/* MIN_SVS */
	VDD_LOWER_D2,		/* LOW_SVS_D2 */
	VDD_LOWER_D1,		/* LOW_SVS_D1 */
	VDD_LOWER,		/* LOW_SVS / SVS2 */
	VDD_LOW,		/* SVS */
	VDD_LOW_L0,		/* SVS_L0 */
	VDD_LOW_L1,		/* SVS_L1 */
	VDD_NOMINAL,		/* NOM */
	VDD_NOMINAL_L1,		/* NOM_L1 */
	VDD_HIGH,		/* TURBO */
	VDD_HIGH_L1,		/* TURBO_L1 */
	VDD_NUM,
};

static const int vdd_corner[] = {
	[VDD_NONE]	= 0,
	[VDD_MIN]	= 48,
	[VDD_LOWER_D2]	= 52,
	[VDD_LOWER_D1]	= 56,
	[VDD_LOWER]	= 64,
	[VDD_LOW]	= 128,
	[VDD_LOW_L0]	= 144,
	[VDD_LOW_L1]	= 192,
	[VDD_NOMINAL]	= 256,
	[VDD_NOMINAL_L1] = 320,
	[VDD_HIGH]	= 384,
	[VDD_HIGH_L1]	= 416,
};

#endif
