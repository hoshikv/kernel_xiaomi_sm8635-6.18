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
* Captured active-slot boot/vendor_boot/init_boot images use header v4;
  boot and vendor_boot page sizes are 4096 bytes. This measures the current
  image format, not every format the bootloader can accept. DTB/DTBO,
  bootconfig, module partitions, signatures, AVB and recovery still need
  a matched 6.18 packaging implementation. The captured vendor ramdisk table
  truncates its single fragment relative to the header's full ramdisk area;
  see DEVICE-EVIDENCE.md before using repacking tools.
* Panel/GPU/camera/firmware userspace interfaces must remain compatible with
  the chosen ROM. No proprietary firmware or 6.1 `.ko` is embedded here.

* The current capture has multiple 6.1 module build identities, including
  vendor-ramdisk copies and system_dlkm artifacts. A matching loaded module
  name does not prove which duplicate artifact was loaded. The live 6.1
  system working is not evidence of compatibility with the 6.18 KMI.
* Published OSS reserved memory differs from the running FDT, including ADSP
  and display carveouts. Do not replace the current DTB with the reference
  merely because it compiles.
