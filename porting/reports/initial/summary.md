# Peridot 6.1 → ACK 6.18 static audit

Mode: `target-source-static-scan`

Target commit: `4af66a6e3fbc7d118b1a9ed775069e4c2cc71a95`

6.1 source commit: `a45d4bfc9c7357cbff7713ef2f60dab718bd6aac`

Legacy precedence: gki_defconfig → pineapple_GKI.config → peridot_GKI.config.

## Explicit config text

| Comparison | Symbols |
| --- | ---: |
| different-value | 13 |
| legacy-only | 504 |
| same | 699 |
| target-only | 132 |

Values are explicit source text, not resolved configuration decisions.

Enabled legacy options without a target-tree Kconfig declaration: **289**.

First 60 (complete list is in audit.json/config-symbols.csv):

* `CONFIG_ANDROID_DEBUG_SYMBOLS=y`
* `CONFIG_ARCH_CLIFFS=y`
* `CONFIG_ARCH_PINEAPPLE=y`
* `CONFIG_ARCH_VOLCANO=y`
* `CONFIG_ARM_QCOM_CPUFREQ_HW_DEBUG=m`
* `CONFIG_BACKLIGHT_QCOM_SPMI_WLED=m`
* `CONFIG_BHS_IRQ=m`
* `CONFIG_BOEFFLA_WL_BLOCKER=y`
* `CONFIG_CORESIGHT_CSR=m`
* `CONFIG_CORESIGHT_HWEVENT=m`
* `CONFIG_CORESIGHT_REMOTE_ETM=m`
* `CONFIG_CORESIGHT_TGU=m`
* `CONFIG_CORESIGHT_TRACE_NOC=m`
* `CONFIG_CPU_IDLE_GOV_QCOM_LPM=m`
* `CONFIG_CRYPTO_POLYVAL_ARM64_CE=y`
* `CONFIG_CRYPTO_SHA2_ARM64_CE=y`
* `CONFIG_CRYPTO_SHA512_ARM64_CE=y`
* `CONFIG_DMABUF_HEAPS_DEFERRED_FREE=y`
* `CONFIG_DMABUF_HEAPS_PAGE_POOL=y`
* `CONFIG_DRM_DP_AUX_BUS=m`
* `CONFIG_DRM_LT9611UXC=m`
* `CONFIG_DRM_MSM_HELPER=m`
* `CONFIG_EDAC_QCOM_LLCC_PANIC_ON_UE=y`
* `CONFIG_EMBEDDED=y`
* `CONFIG_FINGERPRINT_MI_FP=m`
* `CONFIG_GH_ARM64_DRV=m`
* `CONFIG_GH_CPUSYS_VM_MEM_ACCESS=m`
* `CONFIG_GH_CTRL=m`
* `CONFIG_GH_DBL=m`
* `CONFIG_GH_IRQ_LEND=m`
* `CONFIG_GH_MEM_NOTIFIER=m`
* `CONFIG_GH_MSGQ=m`
* `CONFIG_GH_PANIC_NOTIFIER=m`
* `CONFIG_GH_PROXY_SCHED=m`
* `CONFIG_GH_RM_BOOSTER=m`
* `CONFIG_GH_RM_DRV=m`
* `CONFIG_GH_SECURE_VM_LOADER=m`
* `CONFIG_GH_TLMM_VM_MEM_ACCESS=m`
* `CONFIG_GH_VIRT_WATCHDOG=m`
* `CONFIG_GIC_INTERRUPT_ROUTING=m`
* `CONFIG_GUNYAH_DRIVERS=y`
* `CONFIG_GUNYAH_VCPU=y`
* `CONFIG_HVC_GUNYAH=m`
* `CONFIG_I2C_MSM_GENI=m`
* `CONFIG_I3C_MASTER_MSM_GENI=m`
* `CONFIG_INPUT_AW86927_HAPTIC=m`
* `CONFIG_INPUT_FINGERPRINT=y`
* `CONFIG_INPUT_QCOM_HV_HAPTICS=m`
* `CONFIG_INTERCONNECT_QCOM_CLIFFS=m`
* `CONFIG_INTERCONNECT_QCOM_DEBUG=m`
* `CONFIG_INTERCONNECT_QCOM_PINEAPPLE=m`
* `CONFIG_INTERCONNECT_QCOM_VOLCANO=m`
* `CONFIG_INTERCONNECT_TEST=m`
* `CONFIG_IOMMU_IO_PGTABLE_FAST=y`
* `CONFIG_IPA3=m`
* `CONFIG_IPC_LOGGING=m`
* `CONFIG_IPC_LOG_MINIDUMP_BUFFERS=16`
* `CONFIG_IP_ALWAYS_DEFRAG=y`
* `CONFIG_IP_ALWAYS_DEFRAG_IPV6=y`
* `CONFIG_KPROFILES=y`

## Target board DTS filename scan

No target DTS filenames matching peridot, sm8635 or cliffs.

Legacy binary sample: 143 modules; dependencies in module-dependencies.json.

## Limits

* No Kconfig dependency resolution or generated .config comparison.
* Not-found means no declaration in this target tree, not proof of no replacement.
* Vendor module trees are not scanned for target Kconfig declarations.
* DTS filename scan does not prove SoC support or lack of support.
* 143 modules are a partial legacy dependency sample.
* No compilation, module ABI validation or hardware boot test performed.
