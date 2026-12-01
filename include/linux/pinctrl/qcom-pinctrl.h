/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef __LINUX_PINCTRL_QCOM_H__
#define __LINUX_PINCTRL_QCOM_H__

#include <linux/types.h>

struct resource;

/*
 * Legacy QUP I3C controller IDs, not pinmux selectors. These atomic-safe calls
 * require a bound TLMM with QUP mode registers and a reachable PINCTRL_MSM.
 * Return -ENODEV without a provider, or -ENOENT for an unknown controller ID.
 * Read returns bits [5:0]; write masks the value to bits [5:0] and returns zero.
 */
int msm_qup_read(unsigned int mode);
int msm_qup_write(u32 mode, u32 val);

/* Local TLMM GPIO offset; returns an error if the PDC route is unavailable. */
int msm_gpio_mpm_wake_set(unsigned int gpio, bool enable);

/* Global gpiolib GPIO number; returns the real 4 KiB TLMM register range. */
bool msm_gpio_get_pin_address(unsigned int gpio, struct resource *res);

#endif /* __LINUX_PINCTRL_QCOM_H__ */
