# Device-tree migration staging

Published 6.1 reference: MiCode/kernel_devicetree, `peridot-u-oss`, pinned in the
source lock. The board overlay is `qcom/peridot-sm8635-overlay.dts`; it includes
`peridot-sm8635.dtsi`, which pulls in `peridot-pinctrl.dtsi`,
`xiaomi-sm8635-common.dtsi` and `cliffs-pm7550ba.dtsi`.

The legacy qcom Makefile selects this overlay through `CONFIG_ARCH_CLIFFS` and
combines it with Cliffs base DTBs. The shared downstream `pineapple` build
family is not evidence that a different SoC's DTB can be used for SM8635.

1. Inventory the original boot DTB/DTBO, IDs, reserved memory and firmware data.
2. Resolve the entire include/binding closure from the pinned reference tree.
3. Map each compatible string to a real 6.18 driver or a separately reviewed port.
4. Migrate clocks, pinctrl, interconnect, regulators, SMMU, UFS and reserved memory
   before attempting display/GPU, camera or radio.
5. Add actual DTS and matching Kbuild entries only when their drivers and
   bindings are ready; run `dtbs_check` against the selected schemas.

No placeholder DTB or renamed SM8650 device tree is installed by this scaffold.
