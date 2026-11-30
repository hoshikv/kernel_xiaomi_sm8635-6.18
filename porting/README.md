# Peridot 6.1 → Android 17 / 6.18

Start with [sources.lock.json](sources.lock.json), [the port plan](docs/PORTING.md),
and [the compatibility boundaries](docs/COMPATIBILITY.md).

| Path | Purpose |
| --- | --- |
| `reference/6.1/` | Pinned legacy config, selected DTS and module dependency snapshots |
| `reference/6.18/` | Pinned ACK config and toolchain constants |
| `configs/` | Reviewed target fragments; legacy fragments are never merged automatically |
| `device-tree/` | DT migration staging and required binding work |
| `drivers/` | Vendor subsystem mapping and dependencies |
| `patches/` | Ordered review queues, initially empty |
| `manifests/` | Local repo manifest overlay for a Kleaf workspace |
| `scripts/` | Snapshot verification, config/Kconfig audit and baseline build entry point |
| `reports/` | Initial audit outputs; new CI reports are preserved in job logs |
| `ci/` | Full-history upstream importer |

Run from the kernel checkout:

```sh
python3 porting/scripts/validate.py
python3 -m unittest discover -s porting/tests -v
python3 porting/scripts/audit.py --kernel-tree . --output porting/reports/generated
```

The bootstrap checkout in `/home/hoshikava/kernel6.18` initially contains only
porting files, to avoid exhausting local storage. Use `--snapshot-only` for a
config-text comparison there. A full source checkout is required for the
Kconfig and target-DTS audit. CI runs that audit on the imported source tree.

The scripts do not modify reference repositories, flash a device, or treat a
successful source audit as a successful device build.
