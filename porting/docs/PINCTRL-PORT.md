# Cliffs / SM8635 TLMM port

## Scope and provenance

This adds the Cliffs TLMM hardware description to ACK `android17-6.18`, with
bounded support for the downstream pinctrl contracts used by the published
Cliffs DT and captured device modules. It is a source port, not proof of boot,
electrical correctness, suspend operation, or 6.1 binary-module compatibility.

The hardware data comes from `hoshikv/kernel_xiaomi_sm8635` commit
`a45d4bfc9c7357cbff7713ef2f60dab718bd6aac`, specifically
`drivers/pinctrl/qcom/pinctrl-cliffs.c`. Its SHA-256 before adaptation was
`e8e52f927d849cefff2f176493b472af4bd512234465519e150d26163fc8440d`.
The corresponding downstream `pinctrl-msm.[ch]`, public `qcom-pinctrl.h` and
`drivers/i3c/master/i3c-master-msm-geni.c` were inspected at the same commit.
The I3C source SHA-256 was
`663c03451772f0d6749d21cc1577f3a958335454a7e352ac27740b834b312799`.
Published MiCode Cliffs DT pin states were inspected separately; they are not
assumed to be the exact original sibling DTS used for the old kernel build.

## Hardware data preservation

A normalized, exhaustive source comparison checked the following:

| Data | Result |
| --- | --- |
| Pin descriptors | All 179 unchanged, including UFS reset at index 178 |
| Normal pin groups | All 178 mux-selector rows unchanged |
| Functions | All 252 names and their 252 membership arrays unchanged |
| PDC map | All 96 GPIO-to-PDC pairs unchanged |
| QUP I3C mode map | All five IDs and register offsets unchanged |
| GPIO register layout | Base `0x100000`, stride `0x1000`, bit positions retained |
| UFS reset | Control `0x1bc004`, I/O `0x1bd000`, bit positions retained |

Every normal downstream `PINGROUP` invocation was parsed: **178 of 178** had
`wake_off = 0` and `wake_bit = -1`. There are no populated separate MPM wake
register entries to copy. The port retains interrupt-wakeup presence bit 6,
enable bit 7, the PDC map and ACK's hierarchical interrupt implementation.
It does not reinterpret `-1` as a valid bit or write a fabricated wake register.

The ACK representation uses `struct pinfunction`, `PINCTRL_PINGROUP` and the
native GPIO-function flags for `gpio` and `egpio`. ACK devres teardown replaces
the removed downstream `msm_pinctrl_remove` callback.

The normal `qcom,cliffs-pinctrl` compatible is registered. The downstream
`qcom,cliffs-vm-pinctrl` compatible and VM irqchip soft dependency are deliberately
not registered: guest interrupt routing, Gunyah memory assignment and the VM
irqchip are not ported by this change.

## eGPIO and downstream pinconf

Only Cliffs enables the new optional SoC flags. Other existing SoC descriptions
leave them zero and retain the ACK paths.

The downstream table has 43 groups with the virtual eGPIO selector at slot 11
and 135 with `NA` there. `egpio_group_only` preserves the downstream ownership
claim guard: selecting an ordinary mux function only claims eGPIO ownership
when that group actually has the eGPIO selector. The check also bounds the slot
and validates the function index. Selecting eGPIO continues through ACK's
existing ownership-release path.

`legacy_pinconf` registers and handles the published DT properties:

| Property | Preserved behavior |
| --- | --- |
| `qcom,apps` | Set ownership bit 12 only when eGPIO-present bit 11 is asserted |
| `qcom,remote` | Clear ownership bit 12 only when eGPIO-present bit 11 is asserted |
| `qcom,i2c_pull` | Set the independent TLMM control bit 13 |

Ownership updates are applied after all ordinary configurations in a group,
as in the downstream implementation. Normal bias operations retain their
legacy two-bit mask and do not implicitly clear the independent I2C pull bit.
The downstream ownership get semantics and I2C custom get convention are
preserved. These custom properties are rejected for SoCs that did not opt in
and for groups without a normal mux table. Existing ACK `input-enable`
compatibility already disables output as the downstream driver did.

The downstream `qcom,gpios-reserved` DT property must be translated by the DT
port to the native `gpio-reserved-ranges` property. For the published list
`8 9 10 11 56 57 58 59 60`, the equivalent ranges are `8 4 56 5`. This avoids a
second legacy parser in the shared core. Check the actual imported board node
and resulting valid mask before hardware use.

## Legacy exported API contracts

The new public `include/linux/pinctrl/qcom-pinctrl.h` declares only implemented
APIs. It does not claim complete downstream header/API compatibility.

### QUP I3C mode controls

The exact exports are `msm_qup_read(unsigned int mode)` and
`msm_qup_write(u32 mode, u32 val)`. The IDs are IBI controller IDs, not pinmux
selectors. Cliffs retains these resource-relative offsets:

| ID | Controller | Offset |
| --- | --- | --- |
| 1 | QUP 1 I3C 0 | `0x1c7000` |
| 2 | QUP 0 I3C 1 | `0x1c8000` |
| 3 | QUP 0 I3C 4 | `0x1c9000` |
| 4 | QUP 0 I3C 6 | `0x1ca000` |
| 5 | QUP 1 I3C 1 | `0x1cb000` |

Reads return bits `[5:0]`; writes write `val & GENMASK(5, 0)` and return zero,
matching the downstream register operation. An unknown ID returns `-ENOENT`;
an absent or unbound provider returns `-ENODEV`.

This is required behavior: the pinned downstream I3C driver obtains the ID
from `qcom,ibi-ctrl-id` and writes `TLMM_I3C_MODE = 0x24` during IBI resource
initialization and resume. A symbol-table scan of the original 409 ELF vendor_dlkm modules in the
December 1, 2026 device capture found `i3c-master-msm-geni.ko` importing
`msm_qup_write`. None of those 409 modules imported `msm_qup_read`; it is retained as
the paired downstream API. This is bounded import evidence, not an assertion
that the captured modules can load on 6.18.

### GPIO wake and physical-address helpers

`msm_gpio_mpm_wake_set(unsigned int gpio, bool enable)` takes a **local TLMM
GPIO offset**, as the downstream implementation does. It validates that GPIO
and its valid mask, requires a PDC-routed line and an asserted hardware wakeup
presence bit, then changes the real interrupt-wakeup enable bit under the
controller lock. It returns `-EINVAL` for an invalid GPIO, `-ENODEV` without a
provider and `-EOPNOTSUPP` when that wake route is unavailable. There is no
separate MPM register fallback for Cliffs and no success-only stub. Consumers
must handle errors; whether all required board lines expose the expected PDC
route remains a hardware validation item.

Captured undefined-symbol consumers were `btpower.ko`, `cnss2.ko`,
`nxp-nci.ko`, `pci-msm-drv.ko`, `stm_nfc_i2c.ko` and `wcd_core_dlkm.ko`.

`msm_gpio_get_pin_address(unsigned int gpio, struct resource *res)` takes a
**global gpiolib GPIO number**. It validates the dynamic gpiochip base, local
offset, valid mask, resource presence and resource bounds. On success it
returns the real 4 KiB register range beginning at that group's control
register, matching Cliffs' downstream default register-size convention.
It returns false for invalid/unavailable inputs. This supplies an address;
it does not implement Gunyah memory sharing or authorize assignment.
Captured consumers were `gh_tlmm_vm_mem_access.ko` and `msm_drm.ko`.

### Bounds, lifetime and concurrency

The optional provider is published only after pinctrl and GPIO initialization.
Probe validates QUP table presence, single-resource layout, 32-bit alignment,
resource bounds and unique IDs before any exported QUP access is enabled.
A second active legacy provider fails with `-EBUSY` rather than silently
replacing the first one.

One raw spinlock serializes provider lookup, helper access and unregistration.
The wake helper additionally takes the existing controller lock while changing
interrupt bits; no core path takes these locks in the reverse order. The devm
unregister action is installed last, so it revokes access before GPIO data or
MMIO mappings are released. Devm action-allocation failure immediately revokes
the provider. The helpers do not sleep while holding these locks. This is a
source-level lifetime/locking review; kernel concurrency has not been exercised
on hardware.

## Validation and remaining boundaries

* Exhaustive hardware-table and selector comparison: passed.
* New driver/header and shared-core patch checkpatch: zero errors or warnings.
* `git diff --check` for assigned files: passed.
* Extracted-source API harness, native GCC with AddressSanitizer and
  UndefinedBehaviorSanitizer: 62 functional checks passed. The harness covers
  absent/removed providers, registration failure and duplication, unknown IDs,
  six-bit writes/readback, invalid QUP tables, GPIO bounds and valid masks,
  missing PDC routes/presence bits, wake enable/disable and address bounds.
  It substitutes userspace register/lock/device primitives and does not test
  actual kernel concurrency or electrical behavior. Temporary harness and logs
  are kept outside the source tree on the same requested volume.
* Extracted-source pinconf harness with AddressSanitizer and
  UndefinedBehaviorSanitizer: 36 checks passed, including ownership-last
  write ordering, final-owner precedence, unsupported/non-eGPIO groups,
  I2C-pull independence, and unchanged input-enable behavior. The harness
  suppresses the existing signed/unsigned loop warning, as the kernel build
  does; production source was not weakened for the harness.
* Targeted arm64 kernel objects: `pinctrl-cliffs.o`, `pinctrl-msm.o` and the
  unchanged `pinctrl-sm8650.o` compiled with `W=1` and zero warnings in the
  shared component build. Resolved configuration explicitly had
  `CONFIG_ARCH_QCOM=y`, `CONFIG_PINCTRL_MSM=y` and `CONFIG_PINCTRL_CLIFFS=m`.
  The build used Clang 23.1.5 with host GCC/G++; the retained shared log is
  `logs/component-final-build.log` on the work volume. This was object
  compilation, not module linkage or a completed kernel build.

The broader device evidence later included additional vendor_boot modules;
the import scan above remains explicitly limited to the original 409-module
vendor_dlkm archive. Mixed capture module identities are not load identity.

The local component compiler is distro Clang 23.1.5, not ACK's pinned
`r596125`. Component compilation does not substitute for a clean ACK Kleaf
baseline, a linked kernel, modpost/KMI validation, DT schema checks or boot.

Not ported or certified here: the VM compatible/irqchip, Gunyah assignment,
downstream direct-connect interrupt extensions, spare-register helpers,
downstream hibernation/register-save extensions and vendor debug hooks.
No captured 6.1 module was inserted or modified, and no kernel was flashed,
booted or tested for suspend/resume. Required consumers still need source/API
migration and 6.18 rebuilds; restoring these symbols alone does not satisfy
those migrations.
