# Target config fragments

No device fragment is enabled yet. Start from the unchanged ACK 6.18 arm64
`gki_defconfig`, then resolve the config audit one subsystem at a time. Place
reviewed fragments here with the matching patch queue; do not copy the 6.1
`pineapple_GKI.config` or `peridot_GKI.config` into `arch/arm64/configs/vendor/`
and assume unknown symbols survived.

For a reviewed fragment in a prepared build workspace, use the kernel's
`scripts/kconfig/merge_config.sh`, then `make olddefconfig`, and inspect its
resolved `.config` using `scripts/diffconfig`. The static audit only compares
explicit config text and symbol declarations; it cannot resolve dependencies.

Keep 4 KiB page size and the vendor boot contract as the initial investigation
baseline. Review actual bootloader/firmware requirements before changing page
size, VA layout, CFI, Rust, module versioning or Android security options.
