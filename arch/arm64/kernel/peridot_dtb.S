/* SPDX-License-Identifier: GPL-2.0 */
#include <linux/linkage.h>

	.section .init.rodata, "a"
	.balign 8
SYM_DATA_START(peridot_builtin_dtb)
	.incbin "arch/arm64/boot/dts/qcom/sm8635-xiaomi-peridot.dtb"
SYM_DATA_END_LABEL(peridot_builtin_dtb, SYM_L_GLOBAL, peridot_builtin_dtb_end)
