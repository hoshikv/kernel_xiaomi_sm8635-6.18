# Staged Peridot 6.18 port plan

## 0. Reproducible sources and unchanged ACK baseline

Preserve the exact ACK commit and complete ancestry on `upstream/android17-6.18`.
Keep device work as commits on `main`, without rewriting upstream history.
Validate reference hashes and run the config/Kconfig/DTS inventory in CI.
Prepare a separate ACK Kleaf workspace and build the untouched arm64 GKI
baseline. Record `repo manifest -r`, compiler versions, resolved `.config`,
`vmlinux`, `Module.symvers`, `System.map` and build logs. This baseline is not
a Peridot image. **Exit:** baseline build succeeds before vendor changes.

## 1. Minimum SoC and storage dependency closure

Reconcile Cliffs/SM8635 clocks, pinctrl, interconnect, power domains, regulators,
SCM/SMEM/RPMh, GIC/interrupts, PSCI, SMMU, reserved memory, UFS and inline crypto.
Migrate the published Peridot DT includes and bindings against those drivers.
Keep firmware memory ranges tied to verified device evidence. **Exit:** target
DTBs pass selected schemas and necessary drivers build with no unresolved imports.

## 2. Observable early boot

Prepare a test-only kernel with serial/earlycon where available and pstore/ramoops;
check the real DT and bootloader contract before specifying addresses. Preserve
a known working recovery route. Verify USB/ADB, storage visibility and mounting
an initramfs before attempting the normal Android userspace. **Exit:** capture
boot logs and prove correct root/storage discovery on hardware.

## 3. Memory, security, GPU and display

Port secure memory, DMA heaps, hardware fences, Gunyah dependencies as required,
securemsm, MM resource managers, KGSL and display in dependency order. Compare
userspace ioctls, allocator semantics, exported symbols, reference counts and
IOMMU attachment lifetime. **Exit:** reproducible module build/load graph and
hardware GPU/display tests with the chosen firmware/userspace stack.

## 4. Remaining hardware and Android integration

Port touch, fingerprint, haptics, audio/DSP, camera/video/EVA, WLAN/Bluetooth,
modem data, charging, thermal and sensors. Rebuild the complete required module
set, generate depmod/load metadata and package the matching DTB/DTBO and module
partitions. Test suspend/resume, charging limits, encryption and SELinux.
**Exit:** subsystem tests and boot tests pass; measure behavior on the device.

## 5. Optional policy/tuning after hardware stability

Review BORE, ADIOS, Kprofiles, Boeffla and OPlus changes independently. They are
not prerequisites for the base 6.18 port. Preserve upstream security settings
unless a documented compatibility decision requires a change.

Initial code for Cliffs TLMM and GCC now exists, with component compilation
and source-based guard/vote tests. The published DTS reference compiles, and
live-device differences have been measured. This is partial progress in stage 1;
the complete SoC/storage closure and all stage exits remain open. The pinned
Kleaf baseline, final release link, hardware boot and subsystem tests are not
substituted by component checks. See DEVICE-EVIDENCE.md and the subsystem
port reports. Record every result with kernel/module/toolchain pins.
Use `../patches/series` and the ordered queue folders to keep changes reviewable.
