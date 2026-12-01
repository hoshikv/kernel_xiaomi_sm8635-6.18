# Peridot device-tree port

This directory now contains the exact, minimal **downstream 6.1 reference**
include closure for Peridot. It is deliberately separate from
`arch/arm64/boot/dts`: a successful reference compile does not make the legacy
bindings usable by ACK 6.18.

- `reference/qcom/`: 38 unmodified DTS/DTSI files from
  MiCode/kernel_devicetree at `0eeb0f4d031e0554c96c0a9a886cf35242fe8748`
  (`peridot-u-oss`).
- `reference/include/`: 31 directly included binding headers, two transitive
  header entries and two symlink targets, from the pinned 6.1 kernel at
  `a45d4bfc9c7357cbff7713ef2f60dab718bd6aac`. The two Git symlinks remain
  symlinks; their contents are not mistaken for C headers.
- `provenance/`: source commits, per-file Git blob IDs/SHA256/size/mode,
  the include graph, and unmodified upstream NOTICE/Makefile evidence.
- `reference.py`: verifies the complete minimal closure; compiles all five
  entrypoints; applies the overlay to all four bases; exports and compares an
  allowlisted hardware contract; finds literal compatible references in drivers
  and schemas.
- `build-ack-host-tools.sh`: builds DTC and fdtoverlay from the actual target
  kernel's `scripts/dtc` source into an external output directory.
- `migrations/`: isolated, reviewable source migrations, not silently applied
  changes to the pinned reference.
- `evidence/`: build hashes and a reduced, sanitized comparison with the
  captured running tree. Raw DTBs, boot images and device identifiers stay
  outside Git.

The five entrypoints are `cliffs.dts`, `cliffs7.dts`, `cliffsp.dts`,
`cliffs7p.dts` and `peridot-sm8635-overlay.dts`. The original qcom Makefile
combines the Peridot overlay with both Cliffs bases and both APQ variants.
This is not evidence that a Pineapple/SM8650 DTB is interchangeable with SM8635.

See [DEVICE-TREE-PORT.md](../docs/DEVICE-TREE-PORT.md) for commands, observed
device differences, warning counts and remaining migration blockers.
