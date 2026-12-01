# Peridot UFS assessment against ACK 6.18

Assessment date: 2026-12-01. This is a read-only source and captured-FDT
assessment. No storage driver, DTS, Kbuild, kernel configuration or device state
was changed. No storage I/O, module insertion, reset, flash or reboot was run.

## Decision

Use the existing ACK 6.18 UFS HBA and QMP framework as the starting point for a
**dedicated SM8635 port**, not a wholesale replacement by the downstream 6.1
HBA and not an SM8650 compatible alias. The downstream driver explicitly binds
both `qcom,ufs-phy-qmp-v4-pineapple` and `qcom,ufs-phy-qmp-v4-cliffs`, but the
Cliffs-source calibration is not numerically equivalent to ACK's SM8650 data.

A bounded implementation candidate is a separately reviewed SM8635 QMP
configuration with the verified v6 register layout, its own RX/PCS/gear/rate
data, and a matching binding/board migration. Existing SERDES/TX arrays can
only be reused where their literal writes have been compared. That data
configuration alone is insufficient: clocks and rails, reset sequencing,
hibernate behavior, ICE/HWKM, MCQ and platform quirks have unresolved contracts
listed below. No storage-ready or boot-ready result is claimed.

The ARC transport/power-provider blocker already recorded by the main port
remains upstream of storage. Compiling the HBA or observing a similar PHY
family cannot demonstrate that the clocks, power domains or UFS device work.

## Inputs and provenance

- Downstream source: `hoshikv/kernel_xiaomi_sm8635` at
  `a45d4bfc9c7357cbff7713ef2f60dab718bd6aac`, treated as a read-only reference.
- Target: official `android/kernel/common` at
  `138c7acc83d7a377e26da64fa7ee9e4e869c70ef`, ACK 6.18.39. Fifteen target
  HBA/PHY/ICE/API/schema/register-header files were independently fetched from
  official Gitiles at that exact revision; all match the working source bytes.
- DT reference: the unmodified MiCode closure already pinned under
  `porting/device-tree/reference`, applied to the `cliffs` base for comparison.
- Live FDT: the existing 714409-byte capture, SHA256
  `a279e46e8096ad4cf342454570f16b7e103b9c3e1edcfc9b086701cdbadf98b8`.
  It comes from `6.1.175-Kave-Cosmic` on the observed custom Android 17 firmware.
  Matching that version string does not prove its loaded drivers are identical
  to the pinned source.

Downloads, frozen source copies, per-file provenance and generated analysis
remain outside Git under
`$volume/references/peridot-ufs-reference`, where
`volume=/run/user/1000/kernel6.18-volume` points to New Volume. Set
`TMPDIR="$volume/tmp"` for local commands.

`sources.json` contains 33 source records: 18 downstream files verified against
their pinned Git blob IDs and 15 ACK files verified against official Gitiles.
It records full SHA256, source revision, byte count and Git blob ID.
Relevant file hashes are included at the end of this document.

## What the captured DT establishes

Both UFS nodes are enabled, with two lanes per direction:

| Node | Compatible | MMIO |
| --- | --- | --- |
| `/soc/ufsphy_mem@1d80000` | `qcom,ufs-phy-qmp-v4-cliffs` | `0x01d80000 + 0x2000` |
| `/soc/ufshc@1d84000` | `qcom,ufshc` | five regions below |

| HBA reg-name | Base | Size |
| --- | --- | --- |
| `ufs_mem` | `0x01d84000` | `0x3000` |
| `ufs_ice` | `0x01d88000` | `0x8000` |
| `ufs_ice_hwkm` | `0x01d90000` | `0x9000` |
| `mcq_sqd` | `0x01da5000` | `0x2000` |
| `mcq_vs` | `0x01da4000` | `0x10` |

Other captured HBA resources:

- GIC SPI 265, level high.
- `phys = <&ufsphy_mem>` and `phy-names = "ufsphy"`.
- GCC `GCC_UFS_PHY_BCR`, reset name `rst`; a one-cell HBA reset controller is
  provided for the PHY, whose reset is `<&ufshc_mem 0>`.
- Device reset is TLMM GPIO 178, active low. Do not copy SM8650's GPIO 210.
- IOMMU arguments `<0x60 0>` to the apps SMMU, DMA coherent, with downstream
  fastmap/address-pool/MSI properties that need binding review.
- `ufs-ddr` connects Cliffs aggre1 `MASTER_UFS_MEM=48` to mc_virt
  `SLAVE_EBI1=512`. `cpu-ufs` connects gem_noc `MASTER_APPSS_PROC=2` to
  cnoc_cfg `SLAVE_UFS_MEM_CFG=546`. These use the downstream one-cell
  interconnect provider IDs, not native SM8650 IDs or tags.
- `msi-parent` points to the GIC ITS with argument `0x60`.
- `qcom,bypass-pbl-rst-wa` and `qcom,broken-ahit-wa` are present.
- Shared ICE configuration selects enabled `alg3` with core counts
  `<28 28 15 13>`; the other algorithm nodes are disabled.
- There is no `firmware-name` on either UFS node. This does not eliminate
  dependencies on PBL/TrustZone, SCM, RPMh/ARC, command DB, secure ownership or
  on-disk encryption policy.

The allowlisted hardware projection of both nodes exactly matches the
published merged reference after phandles resolve to provider paths.
At the raw-property level, the HBA's reference
`qcom,esi-affinity-mask` is absent from the capture; the PHY has a changed
numeric supply phandle that resolves to the same L1D provider. This is a useful
local match, not full firmware/driver equivalence.

The capture and DT do not establish controller/ICE hardware revision registers,
fuses, the actual UFS device model, negotiated gear/rate, runtime calibration,
error counters or whether existing user data uses raw or wrapped keys.

### Clock and reference-frequency contract

The HBA's nine clocks, in DT order:

| HBA clock name | Provider and downstream ID |
| --- | --- |
| `core_clk` | GCC `GCC_UFS_PHY_AXI_CLK = 112` |
| `bus_aggr_clk` | GCC `GCC_AGGRE_UFS_PHY_AXI_CLK = 7` |
| `iface_clk` | GCC `GCC_UFS_PHY_AHB_CLK = 111` |
| `core_clk_unipro` | GCC `GCC_UFS_PHY_UNIPRO_CORE_CLK = 124` |
| `core_clk_ice` | GCC `GCC_UFS_PHY_ICE_CORE_CLK = 114` |
| `ref_clk` | RPMh `RPMH_LN_BB_CLK3 = 4` |
| `tx_lane0_sync_clk` | GCC `GCC_UFS_PHY_TX_SYMBOL_0_CLK = 122` |
| `rx_lane0_sync_clk` | GCC `GCC_UFS_PHY_RX_SYMBOL_0_CLK = 118` |
| `rx_lane1_sync_clk` | GCC `GCC_UFS_PHY_RX_SYMBOL_1_CLK = 120` |

`freq-table-hz` allows 100–403 MHz for core, UniPro and ICE core; the six other
entries are zero min/max. Native `ufshcd-pltfrm.c` still parses this property
when not using OPPs. It explicitly rejects supplying both an OPP table and
`freq-table-hz`. Therefore a migration must choose and validate one model.

The PHY's nine input clocks are `ref_clk_src` (RPMh CXO PAD, ID 27),
`ref_aux_clk` (GCC AUX, 116), `qref_clk` (TCSR UFS CLKREF EN, 2), the three
GCC RX0/RX1/TX0 symbol muxes (119/121/123), and the corresponding three
standalone symbol-clock providers. Native QMP's modern binding instead has
three inputs named `ref`, `ref_aux`, `qref` and exposes its own three symbol
clock outputs via `#clock-cells = <1>`. The existing Cliffs GCC port uses firmware
parent names for these symbol clocks, so a native topology needs matching GCC
input phandles and names, not just a PHY-compatible change.

The captured `xo_board` is 76.8 MHz. The pinned Cliffs RPMh source explicitly
reuses Pineapple's XO PAD divider of two, then another divide-by-two for
`bi_tcxo`. It also gives LN_BB_CLK3 a divide-by-two. Thus the source-derived
CCF rates are:

- PHY CXO PAD reference: 38.4 MHz.
- GCC `bi_tcxo`: 19.2 MHz.
- HBA LN_BB_CLK3 reference: 38.4 MHz.

These are calculations from source and the captured parent clock, not measured
signal frequencies. They require the actual Cliffs RPMh/ARC/TCSR transport and
provider implementation.

### Supply and power-domain contract

| Consumer supply | Captured provider / downstream requirement |
| --- | --- |
| PHY `vdda-phy` | L1D; load 213030 µA; consumer minimum 912000 µV |
| PHY `vdda-pll` | L4B; load 18340 µA; provider fixed at 1.2 V |
| PHY `vdda-qref` | L2B; load 64500 µA; old driver requests 880000–912000 µV |
| PHY `vdd-phy-gdsc` | legacy regulator-style GDSC at `0x19e000` |
| HBA `vdd-hba` | legacy regulator-style GDSC at `0x177004` |
| HBA `vcc` / `vccq` | L12B / L3D, each with a 1200000 µA consumer limit |
| HBA `qcom,vddp-ref-clk` | L5B, 1.2 V reset-pad rail |
| HBA `qcom,vccq-parent` | S2B parent rail; 210000 µA |
| HBA `qcom,vccq-shutdown` | L3D shutdown sequencing rail |

The old common PHY explicitly sequences PHY GDSC, qref rail, analog PHY,
analog PLL, interface/reference clocks and optional ref-pad supply. Its
power-collapse path also changes RX-interface pull-down bits.
Native QMP bulk-enables its configured regulators, bulk-enables clocks, and
sets PCS power-down control. Existing SM8650 regulator loads are
205000/17500 µA, not the captured 213030/18340 µA. A dedicated configuration
must preserve the intended voltage/load and additional rail/domain policy.

The current Cliffs GCC source has no `gdscs` descriptor export. The two
downstream `qcom,gdsc` regulator nodes cannot be presumed to become native
power domains automatically. Adding the appropriate GDSC providers and
mapping native `power-domains` is separate required work; importing the
vendor's regulator-style layout is not proof that the domains are powered.

## Numeric PHY comparison: same layout, different calibration

The old filename says `qmp-v4`, but its literal block layout is exactly the
v6 offset layout used by native QMP here:

| Block | Offset from PHY base |
| --- | --- |
| SERDES COM | `0x0000` |
| PCS | `0x0400` |
| TX0 / RX0 | `0x1000 / 0x1200` |
| TX1 / RX1 | `0x1800 / 0x1a00` |

The assessment preprocesses the old header and selected ACK register headers
with host CPP, expands every literal offset/value, adds the lane offsets,
applies the source's actual G4/G5 and Rate A/B table selection, then compares
final register maps. Native's power-on write to `0x404=1` is accounted for
outside its tables. This is final-state comparison, not an ordering or
hardware-equivalence proof.

The downstream base table has 108 writes, plus two G4 overrides, one
two-lane override and two Rate-B overrides as applicable.

| Mode | Equal final values | Different final values | Old-only registers |
| --- | ---: | ---: | ---: |
| G4 Rate A | 99 | 7 | 2 |
| G4 Rate B | 100 | 6 | 2 |
| G5 Rate A | 101 | 7 | 0 |
| G5 Rate B | 102 | 6 | 0 |

The six RX differences apply to both lanes in every mode:

| PHY-relative offset | Downstream Cliffs source | Native SM8650 |
| --- | --- | --- |
| `0x1474` / `0x1c74`, RX mode-rate4 B0 | `0x1b` | `0x24` |
| `0x1478` / `0x1c78`, RX mode-rate4 B1 | `0x1b` | `0x24` |
| `0x1484` / `0x1c84`, RX mode-rate4 B4 | `0x5d` | `0x4f` |

In Rate A, old PCS_CTRL1 at `0x420` ends at `0xc0`, while native SM8650
uses `0xc1`. The old Rate-B overlay changes it to `0xc1`. The old G4 path
still writes `0x52c=0x4d` and `0x620=0x9e` from its G5 base; native G4 does
not write those two registers. There are no native-only final register
addresses in this comparison.

Therefore sharing the block layout is a useful implementation lead, but
aliasing to native SM8650 would change concrete calibration state. Even the
remaining equal final values do not prove equal sequencing, power-on reset
defaults, margin, retention or support across flash vendors.

Reproduction artifacts, all outside Git:

```sh
export TMPDIR="$volume/tmp"
python3 "$volume/references/peridot-ufs-reference/compare-phy-tables.py"
```

The script uses the frozen source copies in that directory and writes
`table-comparison.json` with expanded numeric tables and all four differences.
It performs preprocessing and arithmetic only; it does not access hardware.

## PHY and HBA API/behavior deltas

| Contract | Pinned 6.1 source | ACK 6.18 / consequence |
| --- | --- | --- |
| PHY submode | enum G4=1, G5=2 | literal negotiated gear 4/5; do not pass the old enum through |
| PHY reset | common helper obtains HBA reset by index, even on this PCS-SW-reset PHY | existing native v6 config uses PCS software reset; deferred named HBA `ufsphy` reset path is used only for `no_pcs_sw_reset` configs. Resolve sequencing; do not set that flag just to force reset acquisition |
| PHY software reset | old driver explicitly asserts PCS SW_RESET before its tables | native normal v6 calibration clears SW_RESET after configuring, relying on its surrounding reset sequence; repeated calibration/reinit needs review |
| PCS-ready timeout | 10 µs polling, 1 s timeout | 200 µs polling, 10 ms timeout; justify the timeout for this PHY |
| Symbol-clock collapse | old HBA calls private PHY helpers to select XO on entry and PHY symbols on exit | no equivalent private calls in native QMP/HBA; establish a working native CCF/retention sequence |
| RX line configuration / equalizer | private PHY methods control RX linecfg and return G5 deemphasis | use/review native HBA/UniPro mechanisms; old exported helper calls cannot simply link |
| `clk_scale_notify` | HBA, bool, phase | adds target `unsigned long` frequency |
| Power negotiation | old `pwr_change_notify` receives desired and final settings | native splits `negotiate_pwr_mode` from `pwr_change_notify`; transplanting the old callback has the wrong signature and policy placement |
| Inline crypto | variant `program_key` and QTI custom profile | native blk-crypto low-level operations and `qcom_ice`; old struct initialization does not carry across |
| ESI interrupts | old platform-MSI domain API and descriptor iteration | native platform-device MSI allocation and per-queue data; retain native API |
| Vendor instrumentation | IPC logging, minidump, WALT/QoS/thermal, Android hooks and private core fields | preserve the 6.18 HBA and port only demonstrated missing behavior, not the whole 6.1 file |

A generic `qcom,ufshc` literal matches the native HBA, but does not select the
SM8550/SM8650 match-data flags (`BROKEN_LSDBS_CAP`, no PHY retention and its
system-suspend level). Those are not safe to enable by claiming the phone is
SM8650. Determine the actual controller revision and required Cliffs quirks
and provide dedicated match data if warranted.

The live `qcom,broken-ahit-wa` and `qcom,bypass-pbl-rst-wa` properties have
parsers in the old HBA but not in the native HBA. The old HBA also has a
shared-ICE power-collapse/hibernate-exit workaround and rail notifiers.
Ignoring these flags is not evidence that the workarounds became unnecessary.

## Two hard resource incompatibilities

### MCQ

Old `ufs_qcom_mcq_config_resource` accepts separate SQD and vendor-specific
ranges and derives a missing MCQ configuration range from the controller's
capability field. Native `ufs_qcom_mcq_config_resource` requires a named
`mcq` resource and returns `-ENODEV` if it is absent. The live DT has no
such range.

Native constants assume configuration offset `0x1c000` relative to the HBA,
SQD at MCQ+`0x5000`, CQD +`0x5080`, SQIS +`0x5040`, CQIS +`0x50c0`,
stride `0x100`, and vendor status at MCQ+`0x4008`. An MCQ base inferred as
`0x01da0000` would line up with the captured SQD and vendor-specific ranges.
That arithmetic is not proof of the configuration resource's full extent or
the controller's actual capability value. A reviewed MCQ resource/binding
and runtime capability check are still required. Keep a deliberately
reviewed single-queue bring-up path separate from claiming MCQ works.

### ICE, HWKM and existing encrypted data

The native ICE consumer helper accepts either a range named `ice` or a
`qcom,ice` phandle to a separate engine. It does not recognize `ufs_ice`.
The live HBA provides neither recognized form, so reaching that helper with
the unchanged DT returns no ICE instance. This can silently remove crypto
capabilities instead of reporting a missing resource.

Renaming just the register is also insufficient:

- The old HBA clock is `core_clk_ice`; native ICE's legacy clock lookup tries
  `ice_core_clk`, `ice`, `core`, then an unnamed clock. Leaving the old name can
  fall back to the wrong HBA clock.
- Native HWKM registers are addressed from the ICE base with
  `HWKM_OFFSET=0x8000`, including offsets through `0xd010`. The old ICE mapping
  is only `0x8000` bytes, with HWKM separately mapped immediately after it.
  A simple rename leaves native wrapped-key accesses outside that mapping.
- The union of the two captured ICE/HWKM ranges is `0x11000` bytes
  (`0x01d88000` to `0x01d99000` exclusive). This documents arithmetic, not
  approval to merge resources. A new combined resource or explicit separate
  mapping needs binding, ownership and register-coverage review.

A dedicated ICE node with an explicit GCC ICE clock, correctly covered MMIO
and `qcom,ice` linkage is the clearer native candidate. It also needs a
reviewed SM8635 binding; an SM8650 ICE-compatible alias is not established.

The old captured configuration includes `SCSI_UFS_CRYPTO_QTI=m`,
`QTI_HW_KEY_MANAGER=m` and `PHY_QCOM_UFS_V4_PINEAPPLE=m`. Native uses
`SCSI_UFS_CRYPTO` / `QCOM_INLINE_CRYPTO_ENGINE` and supports raw keys by
default; wrapped mode is an explicit `qcom_ice.use_wrapped_keys` opt-in and
requires supported ICE/HWKM revisions plus the necessary TrustZone SCM calls.
The native driver does not support HWKM v1.

The shared-ICE core allocation counts do match numerically:
`<28 28 15 13>` equals the native allocator's four constants. That is useful
bounded evidence, but not proof of full crypto equivalence, secure-key
formats, reset handling, on-disk key compatibility or SCM support. Do not
treat disabling crypto or failing to advertise it as a valid way to mount
existing encrypted user data.

## Proposed bounded next implementation

1. Add dedicated SM8635 QMP match/configuration and binding data. Reuse the
   proven v6 offset layout; preserve the six RX differences, Rate-A/B PCS
   behavior and G4 carry-over writes. Check table ordering and software reset,
   rather than claiming the final-state comparison proves them.
2. Migrate PHY inputs and symbol-clock outputs together with Cliffs GCC
   parent phandles. Preserve the source-derived 38.4 MHz pad/device reference
   versus 19.2 MHz GCC XO distinction and the real RPMh/ARC providers.
3. Implement/review UFS HBA and PHY GDSC providers, analog/qref/pad rails,
   GPIO 178 reset and collapse/retention policy. Resolve the extra legacy
   supplies and hibernate/mux/RX-interface behavior explicitly.
4. Keep native HBA APIs. Add only Cliffs-specific match data or small
   callbacks justified by actual revision/capability evidence. Reconcile
   AHIT, PBL reset and shared-ICE collapse behavior before power management.
5. Migrate ICE/HWKM and MCQ resources as distinct reviewed changes, with
   working interconnect and SMMU providers. Separate single-queue,
   plaintext scratch-media bring-up from encrypted-data compatibility.
6. Compile and run schema checks once those changes exist. Hardware testing
   must then establish link startup, negotiated modes, reads, errors,
   suspend/resume, reset recovery, MCQ/ESI and encryption using an authorized
   test plan. None of those runtime results exists from this assessment.

No kernel implementation is made by this document. The remaining missing
evidence includes controller/ICE revisions and fuses, exact firmware SCM
capabilities, reset defaults/retention behavior, a complete native power and
interconnect path, and the actual data-encryption key contract.

## Selected source SHA256 inventory

The complete 33-file inventory is in the external `sources.json` described
above. These hashes identify the principal implementation inputs:

| Source revision | Path | SHA256 |
| --- | --- | --- |
| 6.1 a45d4bfc | `drivers/phy/qualcomm/phy-qcom-ufs-qmp-v4-pineapple.c` | `cdf4ed3c4c9d8941aa7a9f7cfbf0b63b552fa81b2cc3a8a656546ad57c745af1` |
| 6.1 a45d4bfc | `drivers/phy/qualcomm/phy-qcom-ufs-qmp-v4-pineapple.h` | `f99fe35e34a35f70b5b5b1bfb9df6aac0c2aa8b4c70f64b1ccd432701f2a5c4c` |
| 6.1 a45d4bfc | `drivers/phy/qualcomm/phy-qcom-ufs.c` | `837d500c19289cc93b7454165553f7627bef2a74e20948f704f72957b96ba002` |
| 6.1 a45d4bfc | `drivers/ufs/host/ufs-qcom-ice.c` | `65b883983b300146ab195da8e9ba15082b7386c5062bca228708c81f2122622c` |
| 6.1 a45d4bfc | `drivers/ufs/host/ufs-qcom.c` | `2633a0d615189e84a850bbeef9e4676f2d9ef795ffbca62c86ff2ef19944fa83` |
| 6.1 a45d4bfc | `drivers/ufs/host/ufs-qcom.h` | `9be7018eea70df7be2e3176dd0aab28c080b27848c50b90e227f3c0b843626e1` |
| 6.1 a45d4bfc | `include/ufs/ufshcd.h` | `136c17ddccde8448d28f36b5ca12eae40a735230183d22479a9a1dda15e46b8f` |
| 6.18 138c7acc | `drivers/ufs/host/ufs-qcom.c` | `471b37bf18a5cde34ced3885a1a70a160a5897a62c4601d05338b3f4e14b1b2d` |
| 6.18 138c7acc | `drivers/ufs/host/ufs-qcom.h` | `49a1596be6b0d63731527b38e6ac5f989ac747f5a389ac87a71d88bba5e51ede` |
| 6.18 138c7acc | `drivers/phy/qualcomm/phy-qcom-qmp-ufs.c` | `91dd63fc2ae768b51e03c1d66b57083d1c4cd130a533281019fc08277cf98f7b` |
| 6.18 138c7acc | `include/ufs/ufshcd.h` | `8a2d0169e8ab64442fe562b36a481dc4be7a3b17a70f1d6e8265750bad771fde` |
| 6.18 138c7acc | `drivers/soc/qcom/ice.c` | `6db9efeb74598cd9d8be0d96ffed7daf6e80f0d83c41a66b360bb1325c988adc` |
| 6.1 a45d4bfc | `drivers/clk/qcom/clk-rpmh.c` | `75dbdd595d38fc6cf2b35976358a45270c2565076b724e380e6a899cb3cd49d9` |
