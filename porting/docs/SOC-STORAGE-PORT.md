# Cliffs SoC and storage port status

Recorded 2026-12-01. This is a source-port and component-build record, not a
bootability statement. `CONFIG_SM_GCC_CLIFFS` remains disabled by default; no
platform config, running device, or boot image was changed by the clock work.

## Source identity and evidence

Target: ACK android17-6.18, Linux 6.18.39, upstream commit
`138c7acc83d7a377e26da64fa7ee9e4e869c70ef` (see `../sources.lock.json`).
Clock reference: `hoshikv/kernel_xiaomi_sm8635` at
`a45d4bfc9c7357cbff7713ef2f60dab718bd6aac`, specifically
`drivers/clk/qcom/{gcc-cliffs.c,clk-regmap.c,clk-rcg2.c,clk-branch.c,vdd-class.c,vdd-class.h,vdd-level.h}`
and `include/dt-bindings/clock/qcom,gcc-cliffs.h`. Source references are read-only;
no changes to the previous SM8635 repository or any SM8645 repository are needed.

Reference GCC SHA-256:
`7d19636bc7e89f4837f5e044436d1bbae854f7ac927289f729867c0290e3e544`.
The imported binding is byte-identical, SHA-256:
`34f8d0c0230cd1a45de53696dda0128a107cad3fe6f5c1cc12f2f62dbbd133de`.

The separately imported published device-tree reference is pinned in
`../device-tree/provenance/` and `../sources.lock.json`. Its `qcom/cliffs.dtsi`
names GCC `qcom,cliffs-gcc` with seven parent clocks and explicit `vdd_cx-supply`
and `vdd_mx-supply`. In `qcom/cliffs-regulators.dtsi`, CX resolves to the
`cx.lvl` ARC resource and MX to `VDD_MXA_LEVEL` on `mx.lvl`; both suppliers are
children of `qcom,rpmh-arc-regulator`. These are source observations, not proof
that the running device uses identical DT bytes or firmware policy.

## Implemented GCC port

* Added `gcc-cliffs.c` and the exact legacy binding: clock IDs 0–145 and reset
  IDs 0–28 retain their original numbers. There is no SM8650 compatible alias.
* Preserved all 36 `vdd_data` initializers and all 14 frequency tables exactly,
  including the clocks that vote both CX and MX. Kept the original register
  addresses, parent maps, branch masks and resets with one explicit unsupported
  reset marker described below.
* Converted all 31 RCGs from downstream `enable_safe_config`/
  `HW_CLK_CTRL_MODE` to ACK shared-RCG parking operations with
  `hw_clk_ctrl = true`. Their safe source is parent-map selector zero (TCXO).
  This uses ACK's native cached CFG parking implementation; its initial park
  behavior differs from the downstream cache-by-frequency implementation and
  requires device validation. The ACK shared ops do not expose the downstream
  generic RCG duty-cycle callbacks; no reference-DTS consumer of those callbacks
  has been established.
* Added separate voltage-aware shared-RCG, DFS and fixed Lucid EVO PLL ops.
  Existing ACK controllers keep their original ops. Hardware-enabled DFS
  switching selects the voltage-aware DFS ops only when `vdd_data.rate_max`
  exists, so DFS registration does not silently discard voltage hooks.
* Added the five hardware-control branch gates used by UFS through
  `clk_branch2_hw_ctl_ops`. They require a prepared parent and directly toggle
  the gate's hardware-control enable mask; ordinary branch halt polling would
  implement a different contract. Parent rounding failures propagate.
* Adapted `qcom_cc_really_probe()` to ACK's `struct device *` argument. The
  regulator initialization is local to this GCC probe, avoiding changes to
  `qcom_cc_desc` and the registration behavior of unrelated controllers.

ACK's CCF already has `pre_rate_change` and `post_rate_change` hooks. A core
clock-framework backport is not required; the missing functionality was in the
Qualcomm regmap/controller layer.

## Voltage-voting contract and failure behavior

The follow-up [ARC provider assessment](ARC-PROVIDER-ASSESSMENT.md) resolves the
exact legacy source, observed live supply chain, RSC topology mismatch, shared
client aggregation and provider handoff requirements. No ARC provider was
short-ported while those platform contracts remain unresolved.

`vdd-class.c` aggregates per-level votes for a single regulator per rail. The
Cliffs controller owns CX and MX classes and a clock may require either rail
or both. `vdd-level.h` retains the pinned downstream ARC levels:

| Clock level | ARC level |
| --- | ---: |
| NONE | 0 |
| MIN | 48 |
| LOWER_D2 | 52 |
| LOWER_D1 | 56 |
| LOWER | 64 |
| LOW | 128 |
| LOW_L0 | 144 |
| LOW_L1 | 192 |
| NOMINAL | 256 |
| NOMINAL_L1 | 320 |
| HIGH | 384 |
| HIGH_L1 | 416 |

These numbers are performance corners, **not microvolts**. Before obtaining a
supply or making any vote, the code resolves each explicit `*-supply` phandle
and requires its parent to be `qcom,rpmh-arc-regulator`, matching the pinned
reference. It then uses `devm_regulator_get_optional()` as a mandatory get,
which rejects dummy regulators. Missing supplies, different provider bindings,
or unbound providers fail or defer the probe before the GCC register map,
DFS setup or always-on clock writes. A physical-voltage regulator or an RPMh
power-domain phandle cannot be substituted.

The existing ACK regulator driver implements a different VRM/XOB interface;
this change does **not** port a compatible ARC regulator provider. The DT and
provider work is a remaining runtime blocker. Either port that exact corner
provider with its RPMh/CMD-DB behavior or explicitly redesign these votes onto
verified RPMh power domains and OPP performance states, with new unit and
lifetime checks. Adding a compatible string to an unrelated provider is not a
solution.

Behavior of the new clock callbacks:

1. Prepare derives the vote from the actual current clock rate, then records
   it only after all required rails accepted the vote.
2. Before increasing a rate, every required new vote is raised before the old
   votes are released. Failure to acquire a new vote prevents the CCF rate
   change. Earlier new votes are released on partial acquisition failure.
3. Post-change derives the level from the actual recalculated rate, including
   when a hardware `set_rate` operation left the rate unchanged. Decreases
   release the old high vote only after a valid lower vote exists.
4. A failed vote release restores that rail's old vote and warns. Successful
   releases on other rails remain committed. The clock cache tracks the new
   valid vote, ensuring the next increase still raises every required rail.
   This deliberately permits redundant higher votes after regulator errors;
   it avoids a second failed rollback leaving a cache above an actual rail.
5. Unprepare releases the cached current vote. Proxy votes cover initial clock
   registration and are removed after `clk_sync_state()`. Devres cleanup runs
   after clock unregister and clears the controller's remaining votes/handles.
   Partial regulator-get failures clear previously stored class pointers.

The class size and initial proxy vote remain `VDD_HIGH + 1` / HIGH, matching
the pinned GCC. Five PLL tables also contain HIGH_L1 entries; these entries
were preserved, but requesting that level is rejected because it lies outside
the original class size. Enabling those higher rates requires verified provider
support and an explicit class-size/proxy-policy change; no silent undervote or
unreviewed higher initial corner was introduced.

ACK calls the pre hook again during aborted subtree changes and does not call
the post hook for an abort. A successfully raised vote can therefore remain
high until a later successful change or unprepare. This safe overvote is a
known limitation to measure during later runtime power testing. DFS rate
changes initiated outside CCF likewise still require the consumer's proven
clock-voting contract; component compilation does not establish that behavior.

## Binding holes and reset safety

The exact legacy binding has 146 clock IDs, but its driver maps only 136:
eight camera/display/GPU/video AHB/XO clocks are forced on by the original GCC
probe writes, and PCIe RSCC CFG_AHB/XO IDs 46/47 have no clock objects. This port
retains that source behavior; the null-provider slots are not proof that these
clocks are implemented. No fabricated RSCC registers were added.

The legacy reset binding exposes `GCC_PCIE_RSCC_BCR` (11) without a register
initializer. It is now explicitly `QCOM_RESET_UNSUPPORTED`. The shared reset
helper rejects that sentinel with `-EOPNOTSUPP`, and `.reset` propagates the
assert/deassert result. This prevents an absent initializer from toggling
register zero. Existing mapped reset entries retain their original values.
No use of this RSCC reset ID was found in the imported reference qcom DTS
files; that bounded negative search does not establish that every future
consumer avoids it.

## Storage dependency boundary

The pinned downstream UFS PHY source registers both
`qcom,ufs-phy-qmp-v4-pineapple` and `qcom,ufs-phy-qmp-v4-cliffs` against the same
implementation. This proves a downstream sharing choice only. It does not
prove an ACK SM8650 PHY alias: ACK uses a different register-table and resource
contract. The UFS PHY and host port must compare exact register values,
calibration sequences, reset/clock names, reference-clock selection, supply
requirements and host quirks before enabling storage. No PHY code is modified
by this clock port.

GCC itself is also not an SM8650 alias. For example, the pinned Cliffs GPLL1
offset is `0x1000`, while ACK's SM8650 GCC uses `0x4000`, and their clock IDs and
resource sets differ. Neither a successful compile nor related family names
supply the missing hardware proof.

## Verification and remaining gates

Observed component check: GCC, VDD helper, regmap callbacks, RCG2, branch and
alpha-PLL objects compiled for arm64 with the local Clang 23 toolchain and
`HOSTCC=gcc`. The initial attempt with `HOSTCC=clang` encountered ACK's unrelated
`scripts/sorttable.c` `-Wunused-but-set-global` error. Host GCC avoids that
local-toolchain warning without editing the ACK host tool. The final combined
`W=1` rebuild is recorded by the parent bring-up report.

The tracked harness in `../tests/clock-vdd/` (run instructions in its README)
regenerates its test translation unit from the actual `vdd-class.c`, `vdd-class.h`, `clk-regmap.h`
and callback source. With mocked regulators and both UBSan-only and ASan+UBSan builds, it covers raise/lower,
multi-rail acquisition rollback, retained high votes after release errors,
subsequent intermediate raises, enable failure, invalid Fmax/class levels,
failed hardware changes, CCF abort/unprepare, wrong-provider rejection,
partial regulator-get cleanup and proxy release. Both variants passed. Their outputs and input hashes are in the volume
`out/clock-vdd-tests/{ubsan,asan-ubsan}/`. This is a logic
check of the source with mock providers, not a kernel, electrical, timing,
concurrency or hardware test. `git diff --check` also passed.

A direct parser comparison confirmed all 36 voltage-data blocks and 14
frequency tables equal the pinned GCC source and the binding bytes match the
hash above. The raw reference downloads, component output, harness and device
capture remain outside Git under New Volume/kernel6.18. Set `TMPDIR` to that
volume for further work. The local compiler is not the pinned ACK release
compiler; no release/Kleaf baseline, complete link/modpost, schema-validated
target DT, boot image or hardware boot is established by these checks.

Before platform enablement: port the ARC provider or a proven OPP/genpd design;
complete target DT/binding/resource validation; resolve required interconnect,
SCM/SMEM/RPMh, SMMU and UFS dependencies; build/link the full chosen config with
the pinned ACK toolchain; review initial clock parking/always-on policy against
capture evidence; and conduct an authorized observable device boot with a
recovery route. No flashing, rebooting or module insertion was performed.
