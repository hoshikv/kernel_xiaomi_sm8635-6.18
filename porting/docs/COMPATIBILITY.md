# Compatibility boundaries

* The target is the real ACK `android17-6.18` branch, pinned at Linux 6.18.39.
  Branch naming does not certify this device for Android 17.
* There is no assumed binary KMI compatibility between Android 14 / 6.1 and
  Android 17 / 6.18. Rebuild or port the vendor module stack; changing vermagic
  or disabling version checks is not an API migration.
* Current source HEAD is `a45d4bfc9c7357cbff7713ef2f60dab718bd6aac` (6.1.175).
  The 143-module dependency sample was built from the older source commit
  `4239b9ae87f7f82028acdd0508a4f5a9a3ab5fe1`. Keep these identities distinct.
* The 6.1 build script merges `gki_defconfig`, `vendor/pineapple_GKI.config`,
  then `vendor/peridot_GKI.config`. Audits preserve that text precedence.
* The legacy DTS folder is an external symlink. The official MiCode board tree
  is separately pinned; the exact original sibling tree still needs comparison.
* ACK constants at the pin specify Clang `r596125`, Rust `1.91.1.p4` and KMI
  generation `6`. Legacy Clang 17 is not an assumed replacement. The 6.18 GKI
  config enables Rust and GENDWARFKSYMS; use the ACK Kleaf tool environment.
* `build.config.gki.aarch64` at this pin deliberately exits with an error and
  directs users to build-config-less Kleaf. The baseline helper invokes Kleaf.
* A declared Kconfig symbol is not proof that a driver supports the device.
  Static reports do not resolve Kconfig dependencies or certify a build.
* Boot image header v4 / 4 KiB page size are legacy build settings, not measured
  bootloader capabilities. Verify DTB/DTBO packaging, bootconfig, vendor_boot,
  vendor_dlkm/system_dlkm layout, module signatures, AVB and recovery separately.
* Panel/GPU/camera/firmware userspace interfaces must remain compatible with
  the chosen ROM. No proprietary firmware or 6.1 `.ko` is embedded here.
