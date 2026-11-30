# Peridot / POCO F6 — Android 17, Linux 6.18 port workspace

This is the initial port workspace, not a device-ready kernel. The upstream
kernel tree and its complete branch ancestry are preserved. Porting tools and
device notes live in `porting/`, separate from the upstream kernel files.

Destination: **hoshikv/kernel_xiaomi_sm8635-6.18**, private.

* `upstream/android17-6.18`: exact Google ACK source revision
  `138c7acc83d7a377e26da64fa7ee9e4e869c70ef` (Linux 6.18.39).
* `main`: device port work, based directly on that upstream commit.
* `import-control`: bootstrap workflow, separate from Linux history.

Start with [the port workspace](porting/README.md),
[the staged port plan](porting/docs/PORTING.md), and
[the pinned sources](porting/sources.lock.json).

The 6.1 kernel and vendor sources are read-only references. Their commits are
pinned in `porting/sources.lock.json`. Existing 6.1 binary modules cannot
serve as a validated 6.18 module set. No flashable image is produced at this
stage.
