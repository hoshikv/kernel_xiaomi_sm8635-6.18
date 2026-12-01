#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Verify, compile and compare the pinned downstream Peridot DT reference.

Only allowlisted hardware properties enter reports. In particular, /chosen,
bootargs, serial numbers, MAC addresses, raw DTBs and device paths are not copied.
This is a reference-analysis tool, not a boot-image generator or a schema validator.
"""
import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "provenance/manifest.json"
BASES = ("cliffs", "cliffs7", "cliffsp", "cliffs7p")
OVERLAY = "peridot-sm8635-overlay"
IDENTITY_STRINGS = ("model", "compatible")
IDENTITY_CELLS = ("qcom,msm-id", "qcom,board-id", "qcom,pmic-id", "xiaomi,miboard-id")
NUMERIC_PROPERTIES = (
    "#address-cells", "#size-cells", "#clock-cells", "#reset-cells",
    "#power-domain-cells", "#interconnect-cells", "#iommu-cells",
    "#interrupt-cells", "#gpio-cells", "#phy-cells", "#hwlock-cells",
    "interrupts", "bus-width", "clock-frequency", "qcom,ee", "qcom,channel",
    "qcom,gpios-reserved", "gpio-reserved-ranges",
)
STRING_PROPERTIES = (
    "compatible", "clock-names", "reset-names", "interconnect-names",
    "phy-names", "reg-names", "power-domain-names", "device_type", "enable-method",
)
BOOLEAN_PROPERTIES = ("no-map", "reusable", "gpio-controller", "interrupt-controller")
RESOURCES = {
    "clocks": "#clock-cells", "resets": "#reset-cells",
    "power-domains": "#power-domain-cells", "interconnects": "#interconnect-cells",
    "iommus": "#iommu-cells", "phys": "#phy-cells", "hwlocks": "#hwlock-cells",
    "interrupts-extended": "#interrupt-cells",
}


def dump(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def includes(path):
    return re.findall(r'^\s*#\s*include\s*([<"])([^>"\n]+)[>"]',
                      path.read_text(), flags=re.M)


def verify():
    manifest = json.loads(MANIFEST.read_text())
    listed = {item["path"]: item for item in manifest["files"]}
    for rel, item in listed.items():
        path = HERE / rel
        if path.is_symlink() != ("symlink_target" in item):
            raise ValueError("Symlink mode changed: " + rel)
        data = os.readlink(path).encode() if path.is_symlink() else path.read_bytes()
        if path.is_symlink() and os.readlink(path) != item["symlink_target"]:
            raise ValueError("Symlink target changed: " + rel)
        if digest(data) != item["sha256"] or git_blob(data) != item["git_blob_sha1"]:
            raise ValueError("Source content changed: " + rel)
        if len(data) != item["bytes"]:
            raise ValueError("Source length changed: " + rel)
        if path.is_symlink():
            resolved = path.resolve()
            if not resolved.is_relative_to(HERE / "reference/include"):
                raise ValueError("Header symlink escapes staged include tree")
            if resolved.relative_to(HERE).as_posix() not in listed:
                raise ValueError("Missing symlink target: " + rel)

    # Recompute the actual transitive closure; detect missing or gratuitous files.
    seen = set()
    pending = [HERE / "reference" / p for p in manifest["entrypoints"]]
    while pending:
        path = pending.pop()
        rel = path.relative_to(HERE).as_posix()
        if rel in seen:
            continue
        if rel not in listed:
            raise ValueError("Unpinned include: " + rel)
        seen.add(rel)
        if path.is_symlink():
            pending.append(path.resolve())
            continue
        for delim, inc in includes(path):
            child = path.parent / inc if delim == '"' else HERE / "reference/include" / inc
            # Normalize ".." in quoted relative includes without dereferencing symlinks.
            pending.append(Path(os.path.normpath(child)))
    expected = {p for p in listed if p.startswith("reference/")}
    if seen != expected:
        raise ValueError("Closure is not minimal: " + repr(sorted(expected - seen)))
    actual = {p.relative_to(HERE).as_posix() for p in (HERE / "reference").rglob("*")
              if p.is_file() or p.is_symlink()}
    if actual != expected:
        raise ValueError("Unmanifested or missing reference files: " + repr(sorted(actual ^ expected)))
    closure = json.loads((HERE / "provenance/include-closure.json").read_text())
    actual_dts = {}
    external = collections.defaultdict(list)
    for rel in sorted(closure["files"]):
        path = HERE / "reference" / rel
        actual_dts[rel] = []
        for delim, inc in includes(path):
            if delim == '"':
                actual_dts[rel].append((Path(rel).parent / inc).as_posix())
            else:
                external[inc].append(rel)
    if actual_dts != closure["files"]:
        raise ValueError("DTS include graph changed")
    if {k: sorted(v) for k, v in external.items()} != {
            k: sorted(v) for k, v in closure["external_headers"].items()}:
        raise ValueError("External include graph changed")
    return {
        "verified": True, "pinned_files": len(listed),
        "dts_dtsi": len(closure["files"]),
        "direct_external_headers": len(closure["external_headers"]),
        "header_entries_including_symlinks_and_targets": sum(
            p.startswith("reference/include/") for p in listed),
        "sources": manifest["sources"],
    }


def command(argv, log=None, stdout=None):
    result = subprocess.run(argv, stdout=stdout or subprocess.PIPE,
                            stderr=subprocess.PIPE, check=False)
    if log:
        Path(log).write_bytes(result.stderr)
    if result.returncode:
        raise RuntimeError("Command failed: " + shlex.join(map(str, argv)) +
                           "\n" + result.stderr.decode(errors="replace"))
    return result.stdout.decode(errors="replace") if result.stdout is not None else ""


def build(args):
    verified = verify()
    out = args.out.resolve()
    if out.is_relative_to(HERE.parent.parent):
        raise ValueError("Build output must be outside the source tree")
    out.mkdir(parents=True, exist_ok=True)
    cpp = shlex.split(args.cpp)
    dtc = shlex.split(args.dtc)
    overlay_tool = shlex.split(args.fdtoverlay)
    artifacts = []
    warning_counts = {}
    for name in (*BASES, OVERLAY):
        preprocessed = out / (name + ".preprocessed.dts")
        with preprocessed.open("wb") as stream:
            command(cpp + ["-P", "-nostdinc", "-undef", "-D__DTS__",
                           "-x", "assembler-with-cpp",
                           "-I", str(HERE / "reference/qcom"),
                           "-I", str(HERE / "reference/include"),
                           str(HERE / "reference/qcom" / (name + ".dts"))],
                    out / (name + ".cpp.log"), stream)
        suffix = ".dtbo" if name == OVERLAY else ".dtb"
        target = out / (name + suffix)
        log = out / (name + ".dtc.log")
        command(dtc + ["-@", "-I", "dts", "-O", "dtb", "-o", str(target),
                       str(preprocessed)], log)
        warning_counts[name] = dict(collections.Counter(
            re.findall(r"Warning \(([^)]+)\)", log.read_text())))
        artifacts.append({"file": target.name, "bytes": target.stat().st_size,
                          "sha256": digest(target.read_bytes())})
    for name in BASES:
        target = out / (name + "-peridot.dtb")
        command(overlay_tool + ["-i", str(out / (name + ".dtb")),
                               "-o", str(target), str(out / (OVERLAY + ".dtbo"))],
                out / (name + ".overlay.log"))
        artifacts.append({"file": target.name, "bytes": target.stat().st_size,
                          "sha256": digest(target.read_bytes())})
    result = {
        "schema_version": 1, "reference_only": True, "verification": verified,
        "tools": {"cpp": command(cpp + ["--version"]).splitlines()[0],
                  "dtc": command(dtc + ["--version"]).strip()},
        "warning_counts": warning_counts, "artifacts": artifacts,
        "overlay_root_metadata": (
            "libfdt/fdtoverlay does not merge overlay-root model, compatible or "
            "selection IDs. These remain separate bootloader selector metadata; "
            "no root-property fixup is fabricated by this tool."),
        "validation_scope": (
            "Preprocessing, DTC syntax, symbol fixups and libfdt overlay application only. "
            "No dtbs_check, target driver verification, bootability or flashing claim."),
    }
    dump(out / "build-report.json", result)
    return result


class Fdt:
    """Small bounds-checked FDT reader; no external Python dependencies."""

    def __init__(self, path):
        data = Path(path).read_bytes()
        self.sha256 = digest(data)
        self.file_bytes = len(data)
        if len(data) < 40:
            raise ValueError("Short FDT header")
        magic, total, off, strings_off, reserve_off, ver, last, cpu, strings_len, size = (
            struct.unpack_from(">10I", data))
        if magic != 0xd00dfeed or ver < 17 or last > 17 or total > len(data):
            raise ValueError("Not a supported v17 FDT")
        if off + size > total or strings_off + strings_len > total or reserve_off >= total:
            raise ValueError("FDT blocks outside totalsize")
        strings = data[strings_off:strings_off + strings_len]
        end = off + size
        self.nodes = {}
        stack = []
        finished = False

        def word(pos):
            if pos + 4 > end:
                raise ValueError("Truncated FDT structure")
            return struct.unpack_from(">I", data, pos)[0]

        while off < end:
            token = word(off)
            off += 4
            if token == 1:
                nul = data.find(b"\0", off, end)
                if nul < 0:
                    raise ValueError("Unterminated node name")
                name = data[off:nul].decode("ascii")
                off = (nul + 4) & ~3
                stack.append(name)
                path = "/".join(stack) or "/"
                if path in self.nodes:
                    raise ValueError("Duplicate FDT node")
                self.nodes[path] = {}
            elif token == 2:
                if not stack:
                    raise ValueError("Unbalanced END_NODE")
                stack.pop()
            elif token == 3:
                length, name_off = word(off), word(off + 4)
                off += 8
                nul = strings.find(b"\0", name_off)
                if not stack or nul < 0 or off + length > end:
                    raise ValueError("Malformed FDT property")
                name = strings[name_off:nul].decode("ascii")
                path = "/".join(stack) or "/"
                self.nodes[path][name] = data[off:off + length]
                off = (off + length + 3) & ~3
            elif token == 4:
                pass
            elif token == 9:
                if stack:
                    raise ValueError("Unclosed FDT nodes")
                finished = True
                break
            else:
                raise ValueError("Invalid FDT token")
        if not finished or "/" not in self.nodes:
            raise ValueError("Missing FDT_END or root")
        self.memreserve = []
        while reserve_off + 16 <= total:
            address, length = struct.unpack_from(">QQ", data, reserve_off)
            reserve_off += 16
            if not address and not length:
                break
            self.memreserve.append({"address": hex(address), "size": hex(length)})
        else:
            raise ValueError("Unterminated FDT reservation map")
        self.phandles = {}
        for path, props in self.nodes.items():
            value = props.get("phandle", props.get("linux,phandle"))
            if value and len(value) == 4:
                handle = struct.unpack(">I", value)[0]
                if handle in self.phandles:
                    raise ValueError("Duplicate FDT phandle")
                self.phandles[handle] = path

    @staticmethod
    def strings(value):
        if not value:
            return []
        if not value.endswith(b"\0"):
            raise ValueError("String property is not NUL terminated")
        return value[:-1].decode("utf-8").split("\0")

    @staticmethod
    def cells(value):
        if len(value) % 4:
            raise ValueError("Cell property is not 32-bit aligned")
        return list(struct.unpack(">" + "I" * (len(value) // 4), value))

    def inherited(self, path, key, default):
        while path:
            if key in self.nodes[path]:
                value = self.cells(self.nodes[path][key])
                if len(value) != 1:
                    raise ValueError("Invalid address/size cell count")
                return value[0]
            if path == "/":
                break
            path = path.rsplit("/", 1)[0] or "/"
        return default

    def resources(self, value, count_property):
        cells = self.cells(value)
        resources = []
        offset = 0
        while offset < len(cells):
            handle = cells[offset]
            offset += 1
            path = self.phandles.get(handle)
            if path is None:
                return {"unresolved_phandle": hex(handle), "remaining_cells": len(cells) - offset}
            count = self.cells(self.nodes[path].get(count_property, b""))
            if len(count) != 1 or offset + count[0] > len(cells):
                return {"unresolved_provider": path, "count_property": count_property}
            resources.append({"provider": path,
                              "args": [hex(x) for x in cells[offset:offset + count[0]]]})
            offset += count[0]
        return resources

    def project(self, path):
        props = self.nodes[path]
        result = {}
        for key in STRING_PROPERTIES:
            if key in props:
                result[key] = self.strings(props[key])
        status = self.strings(props.get("status", b"okay\0"))[0]
        result["status"] = "okay" if status == "ok" else status
        current = path
        disabled = []
        while current:
            state = self.strings(self.nodes[current].get("status", b"okay\0"))[0]
            if state not in ("okay", "ok"):
                disabled.append(current)
            if current == "/":
                break
            current = current.rsplit("/", 1)[0] or "/"
        result["available_in_tree"] = not disabled
        if disabled:
            result["unavailable_at"] = disabled
        for key in (*NUMERIC_PROPERTIES, "reg", "size", "alignment", "alloc-ranges"):
            if key in props:
                result[key] = [hex(v) for v in self.cells(props[key])]
        if "reg" in props:
            parent = path.rsplit("/", 1)[0] or "/"
            result["reg_parent_cells"] = {
                "address": self.inherited(parent, "#address-cells", 2),
                "size": self.inherited(parent, "#size-cells", 1)}
        for key in BOOLEAN_PROPERTIES:
            if key in props:
                result[key] = True
        for key, count in RESOURCES.items():
            if key in props:
                result[key] = self.resources(props[key], count)
        for key, value in props.items():
            if key.endswith("-supply") or key == "interrupt-parent":
                cells = self.cells(value)
                if len(cells) == 1:
                    result[key] = self.phandles.get(cells[0], "unresolved:" + hex(cells[0]))
        return result

    def category(self, path):
        props = self.nodes[path]
        compat = self.strings(props.get("compatible", b""))
        joined = " ".join(compat)
        if props.get("device_type") == b"cpu\0":
            return "cpu"
        if any(c.startswith("arm,psci") for c in compat) or "arm,armv8-timer" in compat:
            return "cpu-control"
        if any(c.startswith("arm,gic") or c in ("qcom,pdc", "qcom,pcie-pdc") for c in compat):
            return "interrupt"
        if "qcom,cmd-db" in compat or "qcom,smem" in compat:
            return "firmware-shared-memory"
        if path.startswith("/reserved-memory/") or not compat:
            return None
        if "#clock-cells" in props:
            return "clock"
        if "#interconnect-cells" in props:
            return "interconnect"
        if "#iommu-cells" in props or "qcom,qsmmu" in joined:
            return "iommu"
        if any("pinctrl" in c for c in compat):
            return "pinctrl"
        if any("ufs" in c for c in compat):
            return "ufs"
        if any("usb" in c or c == "snps,dwc3" for c in compat):
            return "usb"
        if any(c in ("qcom,rpmh-rsc", "qcom,aoss-qmp", "qcom,spmi-pmic-arb",
                      "qcom,rpmh-vrm-regulator", "qcom,rpmh-arc-regulator") for c in compat):
            return "power-spmi"
        return None

    def snapshot(self):
        root = self.nodes["/"]
        identity = {}
        for key in IDENTITY_STRINGS:
            if key in root:
                identity[key] = self.strings(root[key])
        for key in IDENTITY_CELLS:
            if key in root:
                identity[key] = [hex(v) for v in self.cells(root[key])]
        essential = {}
        reserved = {}
        memory = {}
        for path, props in sorted(self.nodes.items()):
            if path.startswith("/reserved-memory/") and path.count("/") == 2:
                reserved[path] = self.project(path)
            elif props.get("device_type") == b"memory\0":
                memory[path] = self.project(path)
            category = self.category(path)
            if category:
                essential[path] = {"category": category, **self.project(path)}
        return {"sha256": self.sha256, "bytes": self.file_bytes, "identity": identity,
                "memory": memory, "memreserve": self.memreserve,
                "reserved_memory": reserved, "essential_nodes": essential}


def delta(reference, captured):
    common = reference.keys() & captured.keys()
    changed = {}
    for key in sorted(common):
        if reference[key] != captured[key]:
            changed[key] = {"reference": reference[key], "captured": captured[key]}
    return {
        "unchanged": sorted(key for key in common if reference[key] == captured[key]),
        "changed": changed,
        "reference_only": {key: reference[key] for key in sorted(reference.keys() - captured.keys())},
        "captured_only": {key: captured[key] for key in sorted(captured.keys() - reference.keys())},
    }


def compare(args):
    reference = Fdt(args.reference).snapshot()
    captured = Fdt(args.captured).snapshot()
    comparison = {
        "schema_version": 1,
        "scope": "Allowlisted hardware contract only; differences are evidence, not a boot verdict",
        "reference": reference, "captured": captured,
        "identity_differences": delta(reference["identity"], captured["identity"]),
        "memory_differences": delta(reference["memory"], captured["memory"]),
        "reserved_memory_differences": delta(reference["reserved_memory"], captured["reserved_memory"]),
        "essential_node_differences": delta(reference["essential_nodes"], captured["essential_nodes"]),
        "memreserve_equal": reference["memreserve"] == captured["memreserve"],
        "privacy": "No /chosen, bootargs, serial, MAC, raw blob, device path or unrelated property exported",
    }
    if args.overlay:
        identity = Fdt(args.overlay).snapshot()["identity"]
        comparison["overlay_root_selectors"] = identity
        selection = {}
        for key in ("qcom,msm-id", "qcom,board-id", "xiaomi,miboard-id"):
            expected = identity.get(key)
            actual = captured["identity"].get(key)
            if expected is None:
                continue
            selection[key] = ("absent-in-capture" if actual is None else
                              "matches-pair" if len(actual) == 2 and any(
                                  actual == expected[i:i + 2] for i in range(0, len(expected), 2))
                              else "differs")
        for key in ("model", "compatible"):
            if key in identity:
                selection[key] = ("equal" if identity[key] == captured["identity"].get(key)
                                  else "differs")
        comparison["captured_identity_vs_overlay_selectors"] = selection
    comparison["summary"] = {
        name: {key: len(value) for key, value in comparison[name + "_differences"].items()}
        for name in ("identity", "memory", "reserved_memory", "essential_node")
    }
    dump(args.out, comparison)
    return {"out": str(args.out), "summary": comparison["summary"],
            "captured_sha256": captured["sha256"],
            "captured_identity_vs_overlay_selectors":
                comparison.get("captured_identity_vs_overlay_selectors")}


def audit(args):
    """Find literal driver/schema mentions; deliberately not a binding validator."""
    fdt = Fdt(args.tree)
    selected = {p: n for p, n in fdt.nodes.items() if fdt.category(p)}
    wanted = {c for n in selected.values() for c in fdt.strings(n.get("compatible", b""))}
    driver = collections.defaultdict(list)
    schema = collections.defaultdict(list)
    root = args.kernel.resolve()
    compatible_pattern = re.compile(
        r'\.compatible\s*=\s*"([^"]+)"|'
        r'(?:IRQCHIP_DECLARE|TIMER_OF_DECLARE|CLK_OF_DECLARE(?:_DRIVER)?|'
        r'OF_DECLARE_[12](?:_RET)?|RESERVEDMEM_OF_DECLARE|IOMMU_OF_DECLARE)'
        r'\s*\(\s*[^,]+\s*,\s*"([^"]+)"')
    # Scan each source once, rather than starting one recursive search per node.
    for path in sorted((root / "drivers").rglob("*.c")):
        data = path.read_text(errors="replace")
        found = {a or b for a, b in compatible_pattern.findall(data)}
        for value in found & wanted:
            driver[value].append(path.relative_to(root).as_posix())
    primary = {fdt.strings(n["compatible"])[0] for n in selected.values()
               if n.get("compatible")}
    for path in sorted((root / "Documentation/devicetree/bindings").rglob("*.yaml")):
        data = path.read_text(errors="replace")
        for value in primary:
            if re.search(r'(?<![\w,.-])' + re.escape(value) + r'(?![\w,.-])', data):
                schema[value].append(path.relative_to(root).as_posix())
    rows = []
    for path in sorted(selected):
        props = selected[path]
        compat = fdt.strings(props.get("compatible", b""))
        if not compat:
            continue
        candidates = {c: driver[c] for c in compat if driver[c]}
        rows.append({
            "path": path, "category": fdt.category(path), "compatible": compat,
            "available_in_tree": fdt.project(path)["available_in_tree"],
            "literal_driver_matches": candidates,
            "first_compatible_driver_matches": driver[compat[0]],
            "first_compatible_schema_mentions": schema[compat[0]],
            "literal_schema_mentions": {c: schema[c] for c in compat if schema[c]},
            "has_literal_driver_candidate": bool(candidates),
        })
    result = {
        "schema_version": 1, "dtb_sha256": fdt.sha256,
        "scope": (
            "Current source literal match initializers/OF declaration macros and primary "
            "compatible schema mentions only; not config, binding, probe, ABI, phandle or "
            "hardware validation. Macro expansion and dynamically assembled tables are not analyzed."),
        "rows": rows,
        "summary": {"selected_nodes_with_compatible": len(rows),
                    "without_literal_driver_candidate": sum(
                        not row["has_literal_driver_candidate"] for row in rows)},
    }
    result["summary"]["without_first_compatible_driver_match"] = sum(
        not row["first_compatible_driver_matches"] for row in rows)
    result["source_base_commit"] = command(
        ["git", "-C", str(root), "rev-parse", "HEAD"]).strip()
    result["matched_driver_sha256"] = {
        path: digest((root / path).read_bytes())
        for path in sorted({p for entries in driver.values() for p in entries})
    }
    dump(args.out, result)
    return {"out": str(args.out), "summary": result["summary"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("verify", help="Verify exact pinned bytes, symlinks and minimal include closure")
    cmd = sub.add_parser("build", help="Compile five entrypoints and apply overlay to all four bases")
    cmd.add_argument("--out", type=Path, required=True)
    cmd.add_argument("--cpp", default="cpp", help="C preprocessor command (shlex parsed)")
    cmd.add_argument("--dtc", default="dtc", help="DTC command (may use target scripts/dtc/dtc)")
    cmd.add_argument("--fdtoverlay", default="fdtoverlay")
    cmd = sub.add_parser("snapshot", help="Export only the allowlisted hardware contract")
    cmd.add_argument("tree", type=Path)
    cmd.add_argument("--out", type=Path, required=True)
    cmd = sub.add_parser("compare", help="Compare a merged reference DTB with a captured FDT")
    cmd.add_argument("--reference", type=Path, required=True)
    cmd.add_argument("--captured", type=Path, required=True)
    cmd.add_argument("--overlay", type=Path)
    cmd.add_argument("--out", type=Path, required=True)
    cmd = sub.add_parser("audit", help="Find compatible literals in current kernel drivers and schemas")
    cmd.add_argument("--tree", type=Path, required=True)
    cmd.add_argument("--kernel", type=Path, required=True)
    cmd.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.action == "verify":
            result = verify()
        elif args.action == "build":
            result = build(args)
        elif args.action == "snapshot":
            result = Fdt(args.tree).snapshot()
            dump(args.out, result)
            result = {"out": str(args.out), "sha256": result["sha256"],
                      "reserved_memory_nodes": len(result["reserved_memory"]),
                      "essential_nodes": len(result["essential_nodes"])}
        elif args.action == "compare":
            result = compare(args)
        else:
            result = audit(args)
        print(json.dumps(result, indent=2, sort_keys=True))
    except (OSError, ValueError, RuntimeError, struct.error, IndexError) as error:
        print("error: " + str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
