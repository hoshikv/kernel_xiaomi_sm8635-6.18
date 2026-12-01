# Peridot / POCO F6 — Android 17, Linux 6.18 port workspace

This is an in-progress device port, not a boot-ready kernel. Complete ACK
ancestry is preserved. Initial Cliffs pinctrl and GCC ports now modify the
native driver tree; provenance, tests and remaining dependencies live in
`porting/`. Neither a flashable image nor a hardware boot result is claimed.

Destination: **hoshikv/kernel_xiaomi_sm8635-6.18**, private.

* `upstream/android17-6.18`: exact Google ACK source revision
  `138c7acc83d7a377e26da64fa7ee9e4e869c70ef` (Linux 6.18.39).
* `main`: device port work, based directly on that upstream commit.
* `import-control`: bootstrap workflow, separate from Linux history.

Start with [the port workspace](porting/README.md),
[the staged port plan](porting/docs/PORTING.md), and
[the pinned sources](porting/sources.lock.json).

The 6.1 kernel and vendor sources are read-only references. Their commits are
pinned in `porting/sources.lock.json`. Existing 6.1 binary modules cannot
serve as a validated 6.18 module set. No flashable image is produced at this
stage.

## Current implementation and measured evidence

* Cliffs TLMM/pinctrl: original pin/function/PDC/QUP tables, optional QUP and
  GPIO APIs, and scoped legacy pinconf behavior. VM mode is not advertised.
* Cliffs GCC: original clock IDs, frequency tables and voltage-vote tables;
  opt-in vote-aware operations and guarded RPMh ARC supply requirements.
  It defaults off while the power-provider/platform port is incomplete.
* Exact published Peridot/Cliffs DTS closure with reproducible compilation
  and a native reserved-GPIO binding migration. This is a reference tree,
  not integrated as a boot-ready 6.18 board.
* Read-only evidence from the current device: 747 module files across
  vendor_boot/vendor_dlkm/system_dlkm, 495 distinct names; init_boot adds
  one KernelSU module (748 files/496 names overall). Only sanitized
  metadata is stored here; raw partitions and proprietary modules remain local.
* Eleven arm64 component objects pass `W=1` with the resolved test config,
  including two unchanged SM8650 drivers. This uses the local distro compiler,
  not the pinned ACK release environment; it does not certify a boot.
* A full local `Image` plus modules link completed with the same explicit test
  configuration. Hashes, module vermagic, exported legacy symbols and the
  toolchain limitations are recorded in
  [the full-link report](porting/reports/bringup-2026-12-01/full-link-report.json).

See [device evidence](porting/docs/DEVICE-EVIDENCE.md),
[pinctrl](porting/docs/PINCTRL-PORT.md),
[SoC/storage](porting/docs/SOC-STORAGE-PORT.md), and
[device tree](porting/docs/DEVICE-TREE-PORT.md). The UFS-specific gaps and
  native-vs-downstream register comparison are in
  [the UFS assessment](porting/docs/UFS-ASSESSMENT.md).
Run `bash porting/scripts/check-components.sh ABSOLUTE_OUT_DIR` for the
bounded compilation check. CI also verifies the pinned references and builds
them with the ACK tree's own DTC/libfdt.
