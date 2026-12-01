# Cliffs GCC ARC provider assessment

Recorded 2026-12-01. Read-only source/capture assessment; no regulator, RSC,
power-domain or DT driver changes were made for this assessment. The GCC port
remains an opt-in component port with a real platform dependency unresolved.

## Decision and evidence boundary

Do not add a short ARC regulator shim yet. An ARC-only provider can probably
reuse ACK's existing regulator, CMD-DB and RPMh APIs, but that is a bounded
**future design**, not a demonstrated complete platform port. The observed
Cliffs RSC topology is incompatible with ACK's current RSC parser. Boot proxy
handoff, shared logical clients and one-writer ownership also need explicit
closure. A compile-only provider would conceal those dependencies.

Evidence types used below:

* **Pinned source:** `hoshikv/kernel_xiaomi_sm8635` at
  `a45d4bfc9c7357cbff7713ef2f60dab718bd6aac`.
* **ACK source:** android17-6.18 / Linux 6.18.39 upstream
  `138c7acc83d7a377e26da64fa7ee9e4e869c70ef`, as retained in this repository.
* **Observed capture:** `device-capture/2026-12-01/running.dtb`, captured config
  and module list, stored outside Git on the selected work volume. FDT SHA-256
  is `a279e46e8096ad4cf342454570f16b7e103b9c3e1edcfc9b086701cdbadf98b8`.
  Properties were decoded from the FDT structure/string blocks and supply
  phandles were resolved, rather than inferred from node labels.
* **Published OSS reference:** `porting/device-tree/reference/qcom/cliffs.dtsi`
  and `cliffs-regulators.dtsi`, with the separate pin in the device-tree
  provenance record. Its relevant provider chain matches the observed FDT;
  that is not a claim that every property or the whole DTB is identical.

The live FDT and module list do not prove that the running binary was built
from the chosen pinned source commit. CMD-DB auxiliary bytes, actual RPMh
transactions, physical voltage and driver bound-device state have not been
captured by this assessment.

## Exact provider and source provenance

The provider is **`drivers/regulator/rpmh-regulator.c`**, not ACK's similarly
named `drivers/regulator/qcom-rpmh-regulator.c`. The legacy file is 70,244 bytes
and supports VRM, ARC, XOB and PBS. Its ARC regulator compatible is
`qcom,rpmh-arc-regulator` (`rpmh-regulator.c:2114–2134`).

| Pinned source path | SHA-256 |
| --- | --- |
| `drivers/regulator/rpmh-regulator.c` | `77b11f122ec24e81f6fe48fc8329fd1168a5c7af93df6b1120ea59b297946827` |
| `drivers/regulator/proxy-consumer.c` | `9539d488e65dd2b8e3d4d9f17655759703d28af1449d1bf38ee933187a26c0fe` |
| `include/linux/regulator/proxy-consumer.h` | `130df851f401836afdd8cb79a57710b9f4027af4bc93ac5aeadc381b658a3c3d` |
| `drivers/soc/qcom/rpmh-rsc.c` | `b29cd4727f7a1a48af017c24a8dd6e4a87c2c5b330153eb4ef6c1aec71474a3f` |
| `drivers/soc/qcom/rpmh.c` | `9600a107a8e7bc6b9c004921c3a9386130309b315cac02d3dacc9baf6d6d80d0` |
| `include/soc/qcom/rpmh.h` | `62afd18293d26fb6a61469572af63bb188288580a2c4ce8a9584d09adc64b81d` |
| `include/soc/qcom/cmd-db.h` | `714194575227dfceca8c385d1d70e0d6d23afce8759f591f65169f65118afc02` |

Reference files and a parsed acquisition manifest are outside Git in the
volume's `references/peridot-arc-reference/`. The GitHub recursive-tree reply
was truncated; it was used only to identify returned paths, never as proof
that an unlisted path does not exist. Direct pinned raw-file retrieval supplied
the files above. Failed guesses for historical binding document filenames do
not establish that the legacy binding documentation is absent.

## Observed live provider chain

The decoded running FDT gives these exact relationships:

```text
/soc/clock-controller@100000  [qcom,cliffs-gcc; syscon]
  vdd_cx-supply -> /soc/rsc@17a00000/drv@2/
                   rpmh-regulator-cxlvl/regulator-pm_v6c-s1-level
  vdd_mx-supply -> /soc/rsc@17a00000/drv@2/
                   rpmh-regulator-mxlvl/regulator-pm_v8-s8-level
```

Each supplier's parent is `qcom,rpmh-arc-regulator`:

| GCC supply | Resource name | Child `qcom,set` | Init level | Boot proxy |
| --- | --- | ---: | ---: | --- |
| `vdd_cx` | `cx.lvl` | 3 (active + sleep) | 384 | enable; range 384–65535 |
| `vdd_mx` | `mx.lvl` | 3 (active + sleep) | 384 | enable; range 384–65535 |

Both children have `regulator-min-microvolt = 16` and
`regulator-max-microvolt = 65535`. Those property names carry the legacy corner
ABI; the numbers are not physical microvolts. Parent `proxy-supply` points back
to the corresponding normal child, enabling a separate boot-time consumer.

The observed CX resource also has an active-only child
`regulator-pm_v6c-s1-level-ao` (`qcom,set = 1`, init 16) and another all-set child
`regulator-pm_v6c-s1-mmcx-sup-level` (`qcom,set = 3`, init 48). MX also has an
active-only child `regulator-pm_v8-s8-level-ao` (`qcom,set = 1`, init 16).
These logical regulators share each resource and must aggregate together;
implementing only GCC's two normal child nodes is not equivalent.

The captured config enables `CONFIG_REGULATOR_RPMH=m`,
`CONFIG_REGULATOR_PROXY_CONSUMER=m`, `CONFIG_QCOM_RPMH=m` and
`CONFIG_QCOM_COMMAND_DB=m`; `CONFIG_REGULATOR_PROXY_CONSUMER_LEGACY` and
`CONFIG_QCOM_RPMHPD` are disabled. The captured module list contains
`rpmh_regulator`, `proxy_consumer`, `qcom_rpmh` and `cmd_db`. These observations
support the legacy-provider chain, but do not by themselves prove individual
probe success, current votes or source/binary equivalence.

## CMD-DB mapping and client aggregation

Legacy `rpmh-regulator.c:2143–2220` obtains the address from
`cmd_db_read_addr(qcom,resource-name)` and requires
`cmd_db_read_slave_id(...) == CMD_DB_HW_ARC`. ARC level mappings are firmware
CMD-DB auxiliary data, not a fixed global index table:

* `rpmh_regulator_load_arc_level_mapping()` (`:1501–1548`) accepts 1–16
  little-endian `u16` entries; it rejects empty data, odd byte counts and more
  than 32 bytes. It stops at the first zero after entry zero, treating the rest
  as alignment padding. Entry zero itself may legitimately represent OFF.
* Consumer corner values such as 48/128/384 are returned by `list_voltage()`;
  generic regulator range selection maps a consumer range to a selector.
  The RPMh command's `data` is the **selector / hardware level 0–15**, not the
  consumer corner value. Sending 384 directly to ARC would violate this ABI.
* `qcom,init-voltage-level` is rounded upward to the first mapped level that
  satisfies it, or rejected if above all mapped entries (`:1805–1830`).
  The actual `cx.lvl`/`mx.lvl` auxiliary arrays have not been captured here;
  their selector values cannot safely be hard-coded from the DT.

There are two aggregation layers. The regulator framework aggregates consumers
of each individual child regulator. The legacy provider then holds a mutex per
resource and performs per-register maxima across **all logical children**,
separately for active and sleep sets (`:734–763`). It ORs their validity masks.
A child participates according to `qcom,set`: 1 active, 2 sleep, 3 both.

ARC enable is a pseudo-register used only in software. After aggregation,
`rpmh_regulator_handle_arc_enable()` (`:679–704`) masks the level to selector
zero when OFF is supported and aggregate enable is zero; it invalidates the
level if the pseudo-enable is not yet valid. The pseudo-register is never sent
to hardware. Note that the source maximizes level requests first, **not merely
the levels of enabled children**, and only then applies aggregate enable.
Changing that ordering would be a semantic change requiring its own proof.

If CMD-DB entry zero is nonzero, the source removes enable/disable/is_enabled
operations (`:2021–2033`): the resource cannot be modeled as switchable OFF.
That behavior must not be replaced by unconditional selector-zero power-off.

## Active, sleep and wake request semantics

`rpmh_regulator_send_aggregate_requests()` (`:836–978`) is the critical shared
algorithm:

1. Compute active and sleep aggregates and compare valid fields to cached
   successful requests. ARC has one real command register at resource address
   offset zero; the pseudo-enable does not consume another ARC register.
2. Do not send a distinct sleep set until it differs from active for a valid
   sleep field. Once a differing sleep request has been sent,
   `sleep_request_sent` remains sticky and later changed sleep values continue
   to be maintained even if they again equal active.
3. On the first divergence, resend full active values to seed wake-only state.
   Send changed sleep commands asynchronously first, then changed wake-only
   commands, then the immediate active-only command.
4. Use synchronous `rpmh_write()` for increasing active state, and for
   `qcom,always-wait-for-ack`; otherwise use asynchronous active writes. The
   generic source has `next_wait_for_ack` for range-sensitive operations, but
   the ARC selector callback itself does not receive a consumer maximum range
   and does not set that flag.
5. Update cached aggregates only after the corresponding successful call.
   A later failure can leave an earlier sleep/wake cache update committed.
   Enable/disable and selector callbacks restore their own requested value on
   errors, but the multi-state transport update is not atomic. A port must
   handle/retry this deliberately rather than claiming transactional rollback.

ACK retains the required `rpmh_write()` and `rpmh_write_async()` signatures and
state enum. In ACK `drivers/soc/qcom/rpmh.c:111–192`, the controller cache is
keyed by address: active/wake updates the wake value and sleep updates the sleep
value. Only active requests are immediately sent; sleep/wake are cached for
`rpmh_flush()` at the appropriate power transition. Thus a successful async
sleep call does not mean an on-wire sleep transaction occurred at that moment.

## Handoff is a functional dependency

`qcom,init-voltage-level` seeds a request, not a hardware voltage readback.
Unless `qcom,send-defaults` is present on the resource, probe does not simply
send every initial request as one final step (`rpmh-regulator.c:2252–2266`).
Regulator registration and proxy acquisition can themselves trigger requests.
Neither the observed CX nor MX resource has `qcom,send-defaults`.

The provider calls `devm_regulator_proxy_consumer_register()` for each child
(`:2094–2107`). The separate `proxy-consumer.c` acquires the parent's `proxy`
supply, votes the configured range and enable state, and retains that consumer
until the provider's `.sync_state` callback removes it. The captured config
uses this per-device sync-state mode, not the optional legacy
`late_initcall_sync` removal. Proxy cleanup disables its own enable vote,
releases its range with `(0, INT_MAX)`, then puts the handle; actual consumer
votes must remain intact.

ACK has no matching proxy-consumer header/library in its regulator tree.
ACK's ordinary regulator late-unused cleanup is not an equivalent handoff:
`drivers/regulator/core.c:6504–6583` considers use count/always-on and can disable
unused enabled regulators; it does not implement these explicit boot corner
proxy consumers. Stubbing the missing calls would silently remove protection
for firmware-enabled hardware whose real consumers have not probed yet.
The new GCC's own initial HIGH proxy protects GCC registration only; it is not
a substitute for provider-wide handoff of camera/GPU/MMCX and other clients.

A future ARC-only provider could embed a carefully tested ARC-specific proxy
mechanism instead of importing the generic library, but its additional boot
votes must be separate from real client requests, preserve active/sleep scope,
and be dropped only after the supplier's actual consumer graph is synchronized.
It must preserve real requests if a consumer changes state during handoff.

## RSC topology is a concrete platform blocker

The observed FDT and the published OSS reference both have:

```text
rsc@17a00000 [qcom,rpmh-rsc; qcom,drv-count = 3]
  reg-names = drv-0, drv-1, drv-2
  drv@2 [qcom,drv-id = 2; qcom,tcs-offset = 0xd00]
    channel@0
      qcom,tcs-config = <ACTIVE 3>, <SLEEP 2>, <WAKE 2>,
                        <CONTROL 0>, <FAST_PATH 1>
    rpmh-regulator-cxlvl [qcom,rpmh-arc-regulator]
    rpmh-regulator-mxlvl [qcom,rpmh-arc-regulator]
```

Legacy `drivers/soc/qcom/rpmh-rsc.c:1678–1741` allocates the DRV array, creates a
separate device for each `drv` node and stores that DRV's `struct rsc_drv` in
its driver data. It parses channel children (`:1515–1611`) and populates
resource devices below those DRV devices (`:1814`). The legacy RPMh client
lookup (`drivers/soc/qcom/rpmh.c:43–48`) can therefore obtain its controller from
`dev_get_drvdata(client_dev->parent)`.

ACK's same client-parent lookup (`drivers/soc/qcom/rpmh.c:72–77`) also requires
that **immediate parent** driver data be a `struct rsc_drv`. But ACK's RSC
probe is a different one-DRV layout (`drivers/soc/qcom/rpmh-rsc.c:1031–1128`):

* It requires `qcom,drv-id` and `qcom,tcs-offset` on the compatible controller
  node itself, not on a nested `drv` node.
* It selects the named DRV register window and IRQ index using that ID, stores
  one `rsc_drv` on the controller device, then populates its direct children.
* Its `rpmh_probe_tcs_config()` (`:960–1025`) reads `qcom,tcs-config` on that same
  node. It requires exactly four type/count pairs and supports types 0–3.
  The observed channel has five pairs and FAST_PATH type 4, unsupported by
  ACK's `include/dt-bindings/soc/qcom,rpmh-rsc.h`.

Consequently the unmodified observed/OSS RSC node fails ACK probe before an ARC
resource can function. Merely moving an ARC provider device under a node with
the desired name would not satisfy the parent's typed driver-data contract.
Flattening to an ACK one-DRV representation might be possible for DRV2, but
requires proof of TCS ownership/ordering, reserved FAST_PATH allocation,
register-window/IRQ mapping, power-domain or CPU-PM flush behavior, and the
other clients currently under DRV2. Removing FAST_PATH from the property is not
proof that the remaining TCS slots are safe. No such flattening or RSC driver
port was performed here.

## ACK API deltas and framework choices

| Surface | ACK status and consequence |
| --- | --- |
| `rpmh_write`, `rpmh_write_async`, state enum, `tcs_cmd` | Required ARC calls and fields exist with matching signatures. No mailbox rewrite is needed merely to compile ARC. Correct controller parent and lifecycle remain mandatory. |
| `cmd_db_read_addr`, `cmd_db_read_slave_id`, `cmd_db_read_aux_data`, `cmd_db_ready` | Matching APIs exist. New code should propagate readiness/defer errors and validate actual auxiliary data. Legacy ARC calls do not require the missing `cmd_db_is_standalone()` helper. |
| `devm_regulator_register`, `regulator_config`, `of_get_regulator_init_data`, selector/list ops, `min_dropout_uV`, constraint masks | Required interfaces exist. No identified signature break blocks the ARC subset. Preserve selector versus corner units, supply links and constraint behavior. |
| `linux/ipc_logging.h`, `linux/regulator/debug-regulator.h` | Not in the ACK tree. An ARC-only port may replace diagnostics with normal device logging and omit vendor debug registration; importing those subsystems is unnecessary for the voltage contract. |
| `linux/regulator/proxy-consumer.h` and its implementation | Missing and functionally significant. Must be ported or replaced with proven provider-local handoff; must not be stubbed. |
| `qcom,rpmh-regulator-levels.h` | Legacy corner/set ABI header absent in ACK. A future compatible provider needs the pinned header or an explicitly scoped equivalent; ordinary `qcom,rpmh-regulator.h` describes a different interface. |
| `qcom,rpmh-rsc` binding / controller devices | Incompatible source topology and TCS parser as detailed above; a provider-only diff cannot close it. |
| Downstream fast-path/solver RPMh helpers | Several are absent in ACK's public header. The ARC provider does not call them, but legacy RSC/DCVS/other-client functionality must not be assumed to survive their omission. |

ACK `drivers/regulator/qcom-rpmh-regulator.c` supports VRM/XOB physical regulator
resources, not this ARC logical-client ABI. Adding the ARC compatible there
without the mapping, aggregation and handoff work is not valid.

ACK `drivers/pmdomain/qcom/rpmhpd.c` does implement ARC resources through genpd:
CMD-DB mapping, normal/active-only peers, synchronous increases, wake/sleep
updates and highest-corner clamping before sync-state (`:806–889`, `:927–998`,
`:1070–1098`). It is an alternative architecture, not a drop-in regulator:

* The consumer interface is `power-domains`/performance states, rather than
  regulator supply children and `qcom,set` logical clients. Clock and DT
  consumers would need migration together.
* Its pre-sync highest mapped corner differs from the observed provider's DT
  HIGH=384 proxy policy. Its active/wake/sleep ordering also differs.
* A request above the mapped maximum is clamped (`:939–944`) rather than
  rejected. A clock/OPP migration must validate required corner coverage so a
  high-rate request cannot silently receive an insufficient maximum corner.
* Its supported platform match table does not prove Cliffs domain topology.
  No SM8650 compatible alias is established by shared resource names.

There must be **one software aggregation owner for each resource address on a
particular RSC DRV**. ACK's RPMh cache replaces values for an address; it does
not max-aggregate independent regulator and rpmhpd writers. Registering both
frameworks for `cx.lvl`/`mx.lvl` on the same DRV could let a lower later request
overwrite a higher one. Hardware aggregation between different processors or
DRVs does not fix competing writers inside one software vote slot.

## Proposed next closure boundary

Before any ARC provider implementation:

1. Choose and prove an ACK-compatible RSC/DRV2 representation or port the
   required legacy transport features, including reserved TCS and flush/solver
   behavior. Establish immediate-parent device ownership for every RPMh client.
2. Inventory consumers of each CX/MX logical regulator, including active-only,
   all-set and parent-supply clients. Choose either the regulator architecture
   or a complete OPP/genpd migration as the sole owner of each DRV resource.
3. Specify provider boot proxy semantics and sync-state dependencies using the
   observed consumer graph. Preserve unknown/deferred consumers safely.
4. Then implement an opt-in ARC-only provider with the mapped-selector ABI,
   all required children and supplies, error/cache handling, resource identity
   checks and either exact or explicitly documented handoff behavior. Exclude
   unrelated VRM/XOB/PBS functionality rather than claiming it is ported.
5. Test actual implementation with injected CMD-DB maps and multi-client
   active/sleep/wake command traces, initial/default requests, state divergence,
   errors/retries and handoff races; component/link/schema checks precede any
   authorized observable hardware test.

The unresolved controller representation and handoff are concrete platform
closure blockers. No provider patch, Kbuild invocation, device write, module
insertion, reboot or flash was performed during this assessment.
