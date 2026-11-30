# Reference snapshots

All source origins, full commits and content hashes are in `../sources.lock.json`.
The copied files retain their original contents and notices. Kernel source is
subject to the upstream `COPYING` and `LICENSES/` terms; device-tree source keeps
its original licensing. These snapshots are inputs for comparison, not files
installed into the target kernel.

The 6.1 `arch/arm64/boot/dts/vendor` entry is a symlink to
`../../../../../sm8635-devicetrees`. That sibling checkout is not part of the
kernel repository. The official MiCode `peridot-u-oss` source is pinned as a
separate published DTS reference; equivalence to the original sibling is not
assumed. Only selected DTS files are copied here; includes are intentionally
not a standalone compilable DT tree. `devicetree/files.json` inventories the
complete published tree.

The legacy vendor_dlkm inventory covers 143 built modules. Its source records
an older kernel commit than the current source HEAD. It is useful dependency
evidence, not a full stock module inventory and not proof of 6.18 compatibility.
