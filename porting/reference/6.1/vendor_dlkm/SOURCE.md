# Source

Exact source for the 143 modules in this repository. The build release is
`6.1.175-android14-11-ga3b9c44908dd-ab13320413`.

## Build identity

- Kernel: https://github.com/hoshikv/kernel_xiaomi_sm8635
- Kernel commit: `4239b9ae87f7f82028acdd0508a4f5a9a3ab5fe1`
- Vendor modules: `source/modules` submodule
- Vendor modules commit: `90291d4e7c932bda0a66563f739d77ca16e093b2`
- Toolchain: clang 17.0.6

The submodule is a gitlink. A plain clone does not fetch it:

```sh
git submodule update --init --recursive
```

## Provenance

| Group | Count | Source | Commit | Local patch |
| --- | ---: | --- | --- | --- |
| In-tree kernel modules | 80 | `hoshikv/kernel_xiaomi_sm8635` | `4239b9a` | build tree only |
| Audio modules | 41 | `source/modules` (`qcom/opensource/audio-kernel`) | `90291d4` | none |
| Frameboost modules | 3 | `source/frameboost-drivers-0c669ff.tar.zst` | `0c669ff` | `patches/0002`, `patches/0005` |
| Hybridswap modules | 3 | `source/hybridswap-driver-1da9614.tar.zst` | `1da9614` | `patches/0003` |
| OPMD modules | 1 | `source/oplus-missing-drivers-1377c13.tar.zst` | `1377c13` | `patches/0004` |
| Securemsm, mm-drivers, mmrm | 13 | `source/modules` | `90291d4` | `patches/0001` (`msm-mmrm` only) |
| Display (`msm_drm.ko`) | 1 | `source/display-drivers-33f5bf4.tar.zst` | `33f5bf4` | none |
| KGSL (`msm_kgsl.ko`) | 1 | `source/modules` (`qcom/opensource/graphics-kernel`) | `90291d4` | none |
| **Total** | **143** | | | |

> **Important:** `msm_drm.ko` and the 13 securemsm/mm/mmrm modules were not
> rebuilt during the final assembly. They were copied from the earlier legacy
> build outputs at the same kernel release and validated against the module
> dependency and CRC closure. Only `msm_kgsl.ko` was compiled in the final
> assembly step. The source for all of them is included in this repository.

## Source layout

```text
source/
  modules/                                  # git submodule, commit 90291d4
  display-drivers-33f5bf4.tar.zst           # display source, commit 33f5bf4
  frameboost-drivers-0c669ff.tar.zst        # frameboost source, commit 0c669ff
  hybridswap-driver-1da9614.tar.zst         # hybridswap source, commit 1da9614
  oplus-missing-drivers-1377c13.tar.zst     # OPMD source, commit 1377c13
  build.sh                                  # build driver from the legacy build tree
  kernel-4239b9a.md                         # kernel checkout details
  kernel-local-changes.patch                # local kernel build-tree changes
  kernel-untracked.txt                      # local untracked kernel paths
patches/
  0001-mmrm-driver-Kbuild.patch
  0002-frameboost-build.patch
  0003-hybridswap-build.patch
  0004-oplus-missing-build.patch
  0005-frameboost-sched_tune-license.patch
```

The four source archives are source-only `git archive` snapshots. They do not
contain build artifacts or `.git` history.

## Apply the source patches

The module submodule needs the mmrm Kbuild flag:

```sh
git submodule update --init --recursive
patch -d source/modules -p1 < patches/0001-mmrm-driver-Kbuild.patch
```

The standalone vendor archives need their build patches:

```sh
mkdir -p /tmp/peridot-fb /tmp/peridot-hs /tmp/peridot-om
tar -C /tmp/peridot-fb -xf source/frameboost-drivers-0c669ff.tar.zst
tar -C /tmp/peridot-hs -xf source/hybridswap-driver-1da9614.tar.zst
tar -C /tmp/peridot-om -xf source/oplus-missing-drivers-1377c13.tar.zst
patch -d /tmp/peridot-fb -p1 < patches/0002-frameboost-build.patch
patch -d /tmp/peridot-fb -p1 < patches/0005-frameboost-sched_tune-license.patch
patch -d /tmp/peridot-hs -p1 < patches/0003-hybridswap-build.patch
patch -d /tmp/peridot-om -p1 < patches/0004-oplus-missing-build.patch
```

`source/build.sh` is the build driver from the legacy build tree. It defaults
to cloning the vendor modules branch, which would move past the pinned commit.
To reproduce this set, point `MODULES_DIR` at the patched submodule and
`DD_DIR` at the extracted display source. The display remote in the original
script is no longer available.

## Verification

```sh
sha256sum -c SHA256SUMS
git submodule status
```

The module hashes and load order are in `build-info.txt` and `modules.tsv`.
