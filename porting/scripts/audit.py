#!/usr/bin/env python3
"""Static migration evidence; explicitly not a build or Kconfig solver."""
import argparse
from collections import Counter
import csv
import io
import json
from pathlib import Path
import re
import subprocess

from validate import ROOT, validate


def parse_config(text):
    values = {}
    for line in text.splitlines():
        match = re.fullmatch(r"\s*(CONFIG_\w+)=(.*)\s*", line)
        disabled = re.fullmatch(r"\s*# (CONFIG_\w+) is not set\s*", line)
        if match:
            values[match[1]] = match[2].strip()
        elif disabled:
            values[disabled[1]] = "n"
    return values


def declarations(text):
    return re.findall(r"^\s*(?:menu)?config\s+([A-Za-z_0-9]+)\s*(?:#.*)?$",
                      text, re.MULTILINE)


def module_graph(text):
    result = []
    for row in csv.DictReader(io.StringIO(text), delimiter="\t"):
        result.append({"module": row["module"],
                       "hard_dependencies": [x for x in row["depends"].split(",") if x],
                       "softdep": row.get("softdep", ""),
                       "legacy_sha256": row["sha256"]})
    return result


def generate(kernel_tree, output, snapshot_only=False):
    lock = validate()
    legacy = {}
    origins = {}
    for path in lock["legacy_config_order"]:
        values = parse_config((ROOT / path).read_text())
        legacy.update(values)
        origins.update({key: path for key in values})
    target_config = (ROOT / "porting/reference/6.18/gki_defconfig"
                     if snapshot_only else kernel_tree / "arch/arm64/configs/gki_defconfig")
    if not target_config.is_file():
        raise SystemExit("Missing target GKI config; use --snapshot-only in a scaffold checkout")
    target = parse_config(target_config.read_text())
    symbols = {}
    target_board_paths = []
    target_commit = lock["sources"]["android_common"]["commit"]
    if not snapshot_only:
        files = subprocess.check_output(
            ["git", "-C", str(kernel_tree), "ls-files", "-z"], text=True).split("\0")
        target_commit = subprocess.check_output(
            ["git", "-C", str(kernel_tree), "rev-parse", "HEAD"], text=True).strip()
        for name in files:
            path = Path(name)
            if path.name.startswith("Kconfig"):
                for symbol in declarations((kernel_tree / path).read_text(errors="replace")):
                    symbols.setdefault("CONFIG_" + symbol, []).append(name)
            if (name.startswith("arch/arm64/boot/dts/") and
                    path.suffix in {".dts", ".dtsi", ".dtso"} and
                    any(x in path.name.lower() for x in ("sm8635", "peridot", "cliffs"))):
                target_board_paths.append(name)
    rows = []
    for name in sorted(legacy.keys() | target.keys()):
        old, new = legacy.get(name), target.get(name)
        change = ("same" if old == new else "target-only" if old is None else
                  "legacy-only" if new is None else "different-value")
        declaration = ("not-scanned" if snapshot_only else
                       "declared" if name in symbols else "not-found-in-target-tree")
        rows.append({"symbol": name, "legacy_explicit": old, "target_gki_explicit": new,
                     "text_comparison": change, "target_declaration": declaration,
                     "legacy_origin": origins.get(name, ""),
                     "target_kconfig_paths": symbols.get(name, [])})
    modules = module_graph((ROOT / "porting/reference/6.1/vendor_dlkm/modules.tsv").read_text())
    assert len(modules) == lock["binary_reference"]["module_count"], "Module inventory count drift"
    text_counts = dict(sorted(Counter(row["text_comparison"] for row in rows).items()))
    missing = [row for row in rows if row["legacy_explicit"] not in {None, "n"}
               and row["target_declaration"] == "not-found-in-target-tree"]
    report = {"mode": "snapshot-text-only" if snapshot_only else "target-source-static-scan",
              "target_commit": target_commit,
              "upstream_pin": lock["sources"]["android_common"]["commit"],
              "legacy_pin": lock["sources"]["peridot_kernel_6_1"]["commit"],
              "explicit_config_counts": text_counts,
              "enabled_legacy_symbols_without_target_declaration": len(missing) if not snapshot_only else None,
              "target_board_dts_paths": sorted(target_board_paths) if not snapshot_only else None,
              "reference_module_count": len(modules), "config_rows": rows,
              "limitations": ["No Kconfig dependency resolution or generated .config comparison",
                              "Not-found means no declaration in this target tree, not proof of no replacement",
                              "Vendor module trees are not scanned for target Kconfig declarations",
                              "DTS filename scan does not prove SoC support or lack of support",
                              "143 modules are a partial legacy dependency sample",
                              "No compilation, module ABI validation or hardware boot test performed"]}
    output.mkdir(parents=True, exist_ok=True)
    (output / "audit.json").write_text(json.dumps(report, indent=2) + "\n")
    (output / "module-dependencies.json").write_text(json.dumps(modules, indent=2) + "\n")
    with (output / "config-symbols.csv").open("w", newline="") as handle:
        fields = list(rows[0])
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({**row, "target_kconfig_paths": ";".join(row["target_kconfig_paths"])})
    lines = ["# Peridot 6.1 → ACK 6.18 static audit", "",
             f"Mode: `{report['mode']}`", "",
             f"Target commit: `{target_commit}`", "",
             f"6.1 source commit: `{report['legacy_pin']}`", "",
             "Legacy precedence: gki_defconfig → pineapple_GKI.config → peridot_GKI.config.", "",
             "## Explicit config text", "", "| Comparison | Symbols |", "| --- | ---: |"]
    lines += [f"| {key} | {value} |" for key, value in text_counts.items()]
    lines += ["", "Values are explicit source text, not resolved configuration decisions.", ""]
    if not snapshot_only:
        lines += [f"Enabled legacy options without a target-tree Kconfig declaration: **{len(missing)}**.",
                  "", "First 60 (complete list is in audit.json/config-symbols.csv):", ""]
        lines += [f"* `{r['symbol']}={r['legacy_explicit']}`" for r in missing[:60]]
        lines += ["", "## Target board DTS filename scan", ""]
        lines += [f"* `{p}`" for p in sorted(target_board_paths)] or ["No target DTS filenames matching peridot, sm8635 or cliffs."]
    lines += ["", f"Legacy binary sample: {len(modules)} modules; dependencies in module-dependencies.json.",
              "", "## Limits", ""]
    lines += [f"* {limit}." for limit in report["limitations"]]
    (output / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernel-tree", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--snapshot-only", action="store_true")
    args = parser.parse_args()
    generate(args.kernel_tree.resolve(), args.output.resolve(), args.snapshot_only)
