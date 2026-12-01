# Current-device evidence and limits

Captured on 2026-12-01 using read-only `adb exec-out` with `su`. The interrupted
wireless transfer was resumed over USB only after comparing device/kernel
identity and verifying the already complete module archive. No partition write,
module insertion, reboot or flash was performed. Raw files stay outside Git in
the user's New Volume workspace. `reports/device-2026-12-01/summary.json`
contains the byte counts and SHA256 hashes; the offline analyzer rechecks every
capture record before processing it.

## Observations

* Running release: `6.1.175-Kave-Cosmic`, ARM64, 4 KiB pages.
* Reported Android/vendor fingerprint uses the OnePlus CPH2573IN Android 17
  identity while the device properties and hardware FDT identify Peridot.
  Properties may be spoofed or belong to a ported ROM: this is not independent
  proof of stock HyperOS or stock OxygenOS. Compatibility work targets the
  captured artifacts rather than guessing the ROM from a label.
* The initial vendor_dlkm + system_dlkm archive has **409 module files**:
  349 vendor and 60 system. Parsing the active vendor_boot adds **338**.
  Across those three locations: **747 files / 495 distinct names**. The
  generic init_boot ramdisk additionally contains `kernelsu.ko`, giving
  **748 files / 496 distinct normalized names** overall. Duplicate names
  and different artifact hashes are retained rather than silently collapsed.
* `/proc/modules` reports **493 loaded names**. All 493 names appear in the captured files, including the loadable
  KernelSU artifact found in init_boot. No conclusion is
  drawn about which duplicate binary with the same name actually loaded.
* Five vermagic strings occur: 557 files from a `6.1.68 ... maybe-dirty` build,
  88 from a different `6.1.68 ... g57741a5144df-dirty` build, 60 system modules
  from `6.1.138 ... ab14529422`, 42 from `6.1.175-Kave-Cosmic`, and the KernelSU module from `6.1.166-dirty`.
* ELF inventories contain **5219 distinct versioned symbols**. **579** have
  different CRC values across the combined archive. This is a comparison
  between captured artifacts, not a comparison with target 6.18 CRCs, and does
  not establish a problem in the working 6.1 system. All declared hard
  dependency names are represented somewhere in the combined capture.
* Boot, init_boot and vendor_boot use header v4. Boot/vendor_boot use 4096-byte
  image pages. Boot contains a 36,174,336-byte kernel and no generic ramdisk;
  init_boot contains the generic ramdisk. The DTBO table has two entries.

These are static ELF/image observations plus a `/proc/modules` snapshot, not
module-load tests. The analysis does not export kallsyms addresses, command
lines, serials, MAC addresses, raw DTBs, `.ko` files or partition images.

## Vendor ramdisk table discrepancy

The vendor_boot header declares **33,015,719** bytes of vendor ramdisk, but its
only table fragment starts at zero and declares **33,004,726** bytes. The
**10,993** trailing bytes are outside that fragment. Decoding exactly the
fragment fails with an LZ4 truncated-block error. Decoding the complete
header-declared ramdisk area succeeds: **65,471,124** bytes of newc data,
348 entries and 338 modules.

The analyzer records the failed fragment decode and the explicit whole-area
fallback with its own hash. It never modifies the image or silently extends
the table. This apparent repacker/table inconsistency matters for future
repacking; both the table and the decoded payload must be regenerated from a
matched build, rather than copying stale offsets and sizes.

## Reconstruction and port decisions

The device files establish the actual dependency inventory. They do not make
Android 14 / 6.1 binary modules supported on Android 17 / 6.18. Android's KMI
stability boundary is one Android/LTS branch, and the module types, calling
conventions, locking, ownership and UAPI behavior still need a source port.
Neither vermagic rewriting nor disabling version checks implements this work.

Userspace/firmware blobs are separate from kernel `.ko` files. Keeping the
current firmware/HAL stack requires preserving the driver UAPIs, DMA/IOMMU
semantics, secure calls and firmware memory contracts; success has not been
established by these metadata checks. The measured OSS-vs-live carveout and
SMMU differences in DEVICE-TREE-PORT.md must be reconciled before boot trials.

REA binary-session tools were unavailable, and its readiness command could not
start because the installed Node runtime lacked a shared library. No REA
session or decompilation was performed. Analysis used pyelftools, standard
image/newc parsing and the host LZ4 decoder. Source-based tests are reported
separately from runtime observations.

## Reproduce

With Python pyelftools and the `lz4` executable installed:

```sh
export TMPDIR="$WORKSPACE/tmp"
python3 porting/scripts/device_evidence.py \
  --capture "$WORKSPACE/device-capture/2026-12-01" \
  --output "$WORKSPACE/out/device-evidence"
python3 -m unittest discover -s porting/tests -v
```

AOSP references used for format and compatibility boundaries:

* https://android.googlesource.com/platform/system/tools/mkbootimg/+/refs/heads/main/include/bootimg/bootimg.h
* https://source.android.com/docs/core/architecture/partitions/vendor-boot-partitions
* https://source.android.com/docs/core/architecture/kernel/stable-kmi

## Open stage exits

Full ACK release-toolchain baseline; completed RPMh ARC provider/DT contract;
Cliffs interconnect/SMMU/storage/SCM dependency closure; matching vendor driver
source builds; native binding/schema migration; matched boot/module-partition
packaging; then captured hardware boot logs. No boot or blob compatibility
claim is made until those tests provide evidence.

## Local compiler checks are not a release configuration

The local distro Clang 23/GCC host checks resolve a modified GKI-derived
component configuration. Although the input GKI defconfig requests Rust and
Rust Binder, those are **not enabled in the locally resolved config**. This
is recorded explicitly in the component report. The full local Image/link
experiment uses that same configuration; even success would not replace the
pinned Clang r596125 / Rust 1.91.1.p4 Kleaf baseline or establish a release.
