# Peridot / SM8635 device-tree port to ACK 6.18

## Implemented boundary

The source tree is real ACK 6.18.39. The device-tree work currently provides an
unmodified, provenance-checked 6.1 reference, native ACK host-tool compilation,
overlay resolution and a comparison against the actual running FDT. It does not
yet provide a boot-ready 6.18 board DTS, `dtbs_check` result, boot image or hardware
test result. The reference is not added to the architecture DTS Makefile.

The published reference is MiCode/kernel_devicetree `peridot-u-oss`, commit
`0eeb0f4d031e0554c96c0a9a886cf35242fe8748`. Binding headers come from the
read-only 6.1 kernel source at `a45d4bfc9c7357cbff7713ef2f60dab718bd6aac`.
The latter source points `arch/arm64/boot/dts/vendor` at an external
`sm8635-devicetrees` sibling that was not available for inspection. The published
MiCode tree must therefore not be described as identical to that sibling.

The reference closure contains 38 DTS/DTSI files, 31 directly included binding
headers, two transitive binding-header entries, and two symlink targets.
Two additional imported files preserve NOTICE and qcom Makefile evidence.
`provenance/manifest.json` records all 75 imported entries, including source
commit, Git blob SHA1, SHA256, byte count, original mode and symlink targets.
`reference.py verify` checks the bytes, resolves the symlinks and recomputes the
entire include closure, rejecting unpinned, missing or unnecessary source files.

## Reproduce the reference build

Keep all source, temporary files, captures and output on the user's New Volume.
The local no-space mount alias below refers to the same filesystem as
`/run/media/hoshikava/New Volume/kernel6.18`. Replace it with an equivalent local
workspace root on another machine. Host prerequisites are Python 3.9+, a C
compiler/preprocessor, flex and bison. Python uses only its standard library.

```sh
volume=/run/user/1000/kernel6.18-volume
export TMPDIR="$volume/tmp"
cd "$volume/source"
python3 porting/device-tree/reference.py verify

porting/device-tree/build-ack-host-tools.sh \
    "$volume/out/device-tree/ack-host-tools"

python3 porting/device-tree/reference.py build \
    --out "$volume/out/device-tree/ack-dtc" \
    --dtc "$volume/out/device-tree/ack-host-tools/dtc" \
    --fdtoverlay "$volume/out/device-tree/ack-host-tools/fdtoverlay"
```

The standalone host-tool script compiles the actual target tree's DTC/libfdt
sources with the kernel host language standard (`gnu11`); it does not modify
kernel configuration or populate source directories with generated files.

Verified on 2026-12-01 with ACK `DTC 1.7.2-g52f07dcc`: all four base DTBs and the
Peridot overlay compile, and native fdtoverlay applies the overlay to each base.
All nine output hashes also match the host DTC 1.8.1 build. The hashes are in
`porting/device-tree/evidence/2026-12-01-reference-build.json`.

The original sources emit **93 DTC warnings per base and 87 for the overlay**
with ACK DTC. Examples include reg/address-cell layout, unit addresses, graph
ports, GPIO properties and default address/size cells. The build does not
suppress them: each target keeps a full `.dtc.log`, and the report counts each
warning category. Overlay compilation cannot know every target bus's cell
geometry; a successful link still does not validate the resulting bindings.
DTC 1.8.1 emits one fewer graph warning per base.

## Base selection and overlay metadata

`provenance/qcom/Makefile` lists `cliffs.dtb`, `cliffs7.dtb`, `cliffsp.dtb` and
`cliffs7p.dtb` as combinations for the Peridot overlay under `CONFIG_ARCH_CLIFFS`.
The `p` variants are APQ variants from the vendor Makefile, not a recommendation
to use them on this phone.

Standard libfdt overlay application does not copy the overlay-root `model`,
`compatible`, `qcom,board-id` or selector arrays into the base root. The merged
`cliffs-peridot.dtb` therefore retains base Cliffs root metadata. The tool keeps
the overlay-root selectors separate and does not invent bootloader fixups.
A deployable port must establish the actual bootloader DTB/DTBO selection and
root-property update contract from the captured images before packaging.

The captured live IDs select the `cliffs` SM8635 pair, rather than the Cliffs 7
pair: `<614 0x10000>` is present in both the base and overlay selector list.
`cliffs7` uses the other listed SoC ID, 632.

## Compare with the actual running tree

The capture is from 2026-12-01, running `6.1.175-Kave-Cosmic`.
Its vendor identity describes an Android 17 OnePlus build; it is not established
to be stock HyperOS. Treat it as observed firmware, rather than assuming a
particular stock ROM source.

The raw FDT remains outside Git at `device-capture/2026-12-01/running.dtb`:
714409 bytes, SHA256
`a279e46e8096ad4cf342454570f16b7e103b9c3e1edcfc9b086701cdbadf98b8`.

```sh
python3 porting/device-tree/reference.py compare \
    --reference "$volume/out/device-tree/ack-dtc/cliffs-peridot.dtb" \
    --overlay "$volume/out/device-tree/ack-dtc/peridot-sm8635-overlay.dtbo" \
    --captured "$volume/device-capture/2026-12-01/running.dtb" \
    --out "$volume/out/device-tree/live-comparison.json"

python3 porting/device-tree/reference.py audit \
    --tree "$volume/device-capture/2026-12-01/running.dtb" \
    --kernel "$volume/source" \
    --out "$volume/out/device-tree/live-driver-literals.json"
```

The comparison exports only model/compatible/selection IDs, physical memory,
reserved-memory entries and selected CPU, interrupt, clock, pinctrl,
interconnect, IOMMU, UFS, USB, power/SPMI and firmware shared-memory nodes.
Resource phandles are converted to provider paths before comparison.
Status `ok` is normalized to `okay`, including ancestor availability.
It excludes `/chosen`, bootargs, serial/MAC properties, unrelated properties,
raw blobs and host capture paths. It is a partial hardware contract, not a
full-tree equivalence test. Compare exits successfully when it produced the
report; differences do not become a pass verdict.

Live root identity:

| Field | Observed value |
| --- | --- |
| model | Qualcomm Technologies, Inc. Peridot based on SM8635 |
| compatible | qcom,cliffs-mtp; qcom,cliffs; qcom,mtp |
| qcom,msm-id | `<614 0x10000>` |
| qcom,board-id | `<8 0>` |
| xiaomi,miboard-id | absent |

Model and compatible equal the published overlay; MSM/board IDs match its
selector pairs. The published overlay's `xiaomi,miboard-id = <8 0>` is absent
from the capture. The plain libfdt merge differs at root model, compatible and
board ID for the reason above.

### Material differences that block blind reuse

Of 57 reference reserved-memory child paths, 55 have identical projected
hardware properties. One changes and one is absent; the live tree adds four
paths, for 60 live reserved-memory entries.

| Reservation | Published reference | Captured running tree |
| --- | --- | --- |
| adspslpi at `0x9d400000` | size `0x3800000` (56 MiB) | size `0x4500000` (69 MiB) |
| q6_adsp_dtb, size `0x80000` | at `0xa0c00000` | at `0xa1900000` |
| splash_region | absent | address `0xe3940000`, size `0x2b00000` |
| demura_region_0 / _1 | absent | present with zero address/size |

`/memory/reg` is a placeholder in the source and contains the boot-populated
memory-bank list in the running tree. Do not copy that device-specific populated
list into a generic source DTS or discard its relationship to carveouts.

The essential-node projection has 123 unchanged paths, 12 changed paths and
27 live-only paths. The changes include added SMMU TCU/debugchain register
windows and `reg-names` for the apps/GPU SMMUs and their TBUs, plus a live
`dummy-supply` reference on the USB wrapper. Live-only nodes include display/DSI
clock providers, audio clocks and pinctrl, and an extra PMIC regulator.
The reduced differences are recorded in
`porting/device-tree/evidence/2026-12-01-hardware-comparison.json`.
The full allowlisted comparison stays in the external output directory.

## Native binding migrations and remaining blockers

The literal audit looks for exact `.compatible` initializers and common OF
declaration macros in current driver C files, and exact primary-compatible
mentions in schema text. It records matched-file hashes and the source base
commit, but does not preprocess C, inspect all dynamically constructed tables,
enable Kconfig, validate schemas, prove probing or establish ABI compatibility.
A fallback match such as `qcom,adreno-smmu` or a generic UFS host is not proof that
the legacy node's resources follow that driver's binding. Rerun after driver
changes; the source tree is under active porting.

| Area | Required DT/driver work before boot |
| --- | --- |
| TLMM | Match the actual `qcom,cliffs-pinctrl` port and native pinconf properties. Replace the legacy individual reserved-GPIO list with native start/count ranges as described below. |
| GCC / TCSR / RPMh clocks | The Cliffs GCC port is separate work in the real driver tree. Confirm all imported clock/reset IDs and parents, and port missing `qcom,cliffs-rpmh-clk`, TCSR and peripheral clock providers. A `syscon` schema mention is not clock support. |
| Interrupt / power | Verify Cliffs PDC/PCIe PDC bindings, wake parent and interrupt mapping. Check the downstream RPMh RSC child layout and per-regulator compatibles against native RSC/RPMh regulator bindings. |
| Interconnect | The 14 Cliffs fabric providers use downstream `qcom,cliffs-*` compatibles and ID space. Supply real provider drivers/bindings and migrate consumer votes; no SM8650 compatible aliases. |
| SMMU | Reconcile `qcom,qsmmu-v500`, TBU nodes and live extra MMIO windows with a reviewed 6.18 implementation/binding. Validate stream IDs, contexts and firmware ownership; do not turn them into `arm,smmu-v3` by renaming. |
| UFS | The generic `qcom,ufshc` host literal exists in ACK. The legacy `qcom,ufs-phy-qmp-v4-cliffs` PHY does not thereby gain support. Migrate PHY resources, clocks, resets, supplies, interconnects and power domains together. |
| USB | ACK has the `snps,dwc3` child. The legacy `qcom,dwc-usb3-msm` wrapper, eUSB2/SS combo PHYs, repeater, extcon and resources still require the matching native drivers/bindings. |
| Memory / firmware | Resolve ADSP carveout changes, splash/demura ownership, SCM/SMEM/command-db and remoteproc requirements against actual captured firmware before assigning physical memory. |
| Later peripherals | Full display/GPU, audio, camera, touch and radio functionality exceeds this partial projection and requires its own driver ports and schemas. |

The pinned `cliffs.dtsi` contains:

```dts
qcom,gpios-reserved = <8 9 10 11 56 57 58 59 60>;
```

For the native gpiolib range property, the exact same GPIO set is:

```dts
gpio-reserved-ranges = <8 4 56 5>;
```

`migrations/0001-tlmm-native-reserved-gpio-ranges.patch` provides this isolated
one-line source change. It is intended for a working copy of `reference/`, not
the provenance-locked copy. Applied to an isolated external working copy, all
five entrypoints compile and all four overlay merges contain the native property
and omit the legacy property. The exact GPIO set is preserved. Results and hashes
are in `evidence/2026-12-01-gpio-migration.json`. This is still not a complete
native DTS conversion or schema validation.

Only add a migrated board DTS and its real Kbuild entries after the essential
providers, firmware reservations and bootloader selection contract are ready.
Run target `dtbs_check` against actual reviewed 6.18 schemas at that point.
No flash, reboot, module insertion or hardware boot test was performed by this
device-tree work.
