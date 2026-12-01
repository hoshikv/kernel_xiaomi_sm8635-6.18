# Peridot UFS Boot Port Status

## Scope

This report covers the first-stage UFS path required to boot the Peridot (SM8635/Cliffs) board with the Android 17 Linux 6.18 tree. The implementation is isolated on the `peridot/dt-boot` branch; `main` remains limited to the kernel patch set.

## Implemented

- Ported the Qualcomm legacy UFS PHY common layer to the Linux 6.18 tree.
- Ported the QMP v4 Pineapple/Cliffs calibration tables and matched both `qcom,ufs-phy-qmp-v4-pineapple` and `qcom,ufs-phy-qmp-v4-cliffs`.
- Added Cliffs RPMh clock descriptors, including the XO pad clock IDs used by the Peridot device tree.
- Added the 6.18 interconnect provider topology needed for the UFS route from `MASTER_UFS_MEM` to `SLAVE_EBI1`.
- Enabled the UFS PHY, host, Cliffs GCC, Cliffs pinctrl, RPMh/SPMI regulators, PMIC arbiter, RPMh clocks, and UFS interconnect provider as built-in drivers for early boot.

## Build verification

The following command completed successfully with LLVM:

```sh
make O=/run/user/1000/kernel6.18-volume/out/components \
  ARCH=arm64 LLVM=1 \
  HOSTCFLAGS=-Wno-error=unused-but-set-variable \
  Image qcom/peridot-cliffs.dtb -j8
```

The resulting `Image` is approximately 42 MiB. The essential UFS and power-management drivers are present in `modules.builtin` as built-in objects, so first-stage UFS initialization does not depend on the stock 6.1 module ABI.

## Boot artifact

`artifacts/peridot-boot-test-20261201/boot-test.img` contains the new kernel in an Android boot header v4 image. The stock `vendor_boot` and `dtbo` images are retained alongside it so the first hardware test uses the known-good HyperOS vendor ramdisk and DT selection.

## Hardware test status

No device was connected to `adb` or `fastboot` during this build pass. The image has therefore not yet been temporarily booted on hardware. The next test is:

```sh
fastboot boot boot-test.img
```

Use the stock `vendor_boot` and `dtbo` partitions already on the device; do not flash the experimental vendor image during the first test.
