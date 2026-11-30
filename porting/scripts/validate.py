#!/usr/bin/env python3
"""Check immutable reference inputs; never mutate a source repository."""
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]


def validate(root=ROOT):
    lock = json.loads((root / "porting/sources.lock.json").read_text())
    assert lock["schema_version"] == 1, "Unsupported source lock schema"
    assert lock["destination"]["repository"] == "hoshikv/kernel_xiaomi_sm8635-6.18"
    assert lock["destination"]["visibility"] == "private"
    for key, source in lock["sources"].items():
        assert re.fullmatch(r"[0-9a-f]{40}", source["commit"]), key
    checked = set()
    for snapshot in lock["snapshots"]:
        path = (root / snapshot["file"]).resolve()
        assert path.is_relative_to(root.resolve()), "Snapshot outside repository"
        assert snapshot["file"] not in checked, "Duplicate snapshot"
        checked.add(snapshot["file"])
        assert snapshot["source"] in lock["sources"], "Unknown snapshot source"
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        assert actual == snapshot["sha256"], f"Reference changed: {snapshot['file']}"
    for path in lock["legacy_config_order"]:
        assert path in checked, "Legacy config missing from snapshot hash list"
    for path in ["porting/README.md", "porting/drivers/subsystems.csv",
                 "porting/docs/PORTING.md", "porting/docs/COMPATIBILITY.md",
                 "porting/patches/series", "porting/manifests/peridot.xml"]:
        assert (root / path).is_file(), f"Missing scaffold file: {path}"
    for line in (root / "porting/patches/series").read_text().splitlines():
        name = line.strip()
        if not name or name.startswith("#"):
            continue
        patch = (root / "porting/patches" / name).resolve()
        assert patch.is_relative_to((root / "porting/patches").resolve())
        assert patch.is_file(), f"Missing queued patch: {name}"
    return lock


if __name__ == "__main__":
    try:
        result = validate()
    except (AssertionError, OSError, KeyError, ValueError) as error:
        sys.exit(f"Validation failed: {error}")
    print(f"Validated {len(result['sources'])} pinned sources and "
          f"{len(result['snapshots'])} reference hashes")
