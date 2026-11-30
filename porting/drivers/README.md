# Driver migration staging

Use `subsystems.csv` to choose work by dependency order. Source paths refer to
the pinned 6.1 kernel or vendor module repository, not to implemented 6.18
ports. Keep adapted code in its proper kernel subsystem when ready, with
reviewed patches in the corresponding queue. Avoid one global shim header
that hides API, DMA/IOMMU lifetime or locking differences.

For each module record its exact source, Kconfig, imports/exports, DMA/IOMMU
assumptions, vendor hooks, DT bindings and userspace ABI. Rebuild against the
6.18 kernel with matching toolchain and module versioning, then validate the
resulting dependency/load order. Do not force-load 6.1 `.ko` files.
