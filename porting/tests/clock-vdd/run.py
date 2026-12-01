#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Compile actual clock VDD helpers with userspace stubs and run logic checks."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys


def without_includes(text):
    """Use the source's real declarations/functions with userspace substitutes."""
    return re.sub(r"^#include.*\n", "", text, flags=re.M)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path,
                        help="explicit output directory outside the source tree")
    parser.add_argument("--cc", default="cc", help="host C compiler command")
    parser.add_argument("--sanitize", default="none",
                        choices=("none", "undefined", "address", "address,undefined"))
    args = parser.parse_args()
    temporary = os.environ.get("TMPDIR")
    if not temporary or not Path(temporary).is_dir():
        parser.error("set TMPDIR explicitly to an existing directory on the work volume")

    tests = Path(__file__).resolve().parent
    source = tests.parents[2]
    output = args.out.resolve()
    if output == source or source in output.parents:
        parser.error("--out must be outside the source tree")
    output.mkdir(parents=True, exist_ok=True)
    qcom = source / "drivers/clk/qcom"
    inputs = {}

    def read(path):
        raw = path.read_bytes()
        inputs[str(path.relative_to(source))] = hashlib.sha256(raw).hexdigest()
        return raw.decode()

    stubs = read(tests / "stubs.h")
    vdd_header = without_includes(read(qcom / "vdd-class.h"))
    regmap_header = without_includes(read(qcom / "clk-regmap.h"))
    vdd = without_includes(read(qcom / "vdd-class.c"))
    regmap = read(qcom / "clk-regmap.c")
    start = regmap.index("/* The CCF prepare lock")
    end = regmap.index("/**\n * devm_clk_register_regmap", start)
    callbacks = regmap[start:end]
    for name in ("clk_prepare_regmap", "clk_unprepare_regmap",
                 "clk_pre_change_regmap", "clk_post_change_regmap"):
        if f"EXPORT_SYMBOL_GPL({name});" not in callbacks:
            raise ValueError(f"missing production callback: {name}")
    checks = read(tests / "test.c")
    unit = output / "vdd-harness.c"
    executable = output / "vdd-harness"
    unit.write_text(stubs + vdd_header + regmap_header + vdd + callbacks + checks)

    compiler = shlex.split(args.cc)
    command = compiler + ["-std=gnu11", "-O1", "-g"]
    if args.sanitize != "none":
        command += [f"-fsanitize={args.sanitize}", "-fno-omit-frame-pointer"]
    command += ["-o", str(executable), str(unit)]
    version = subprocess.run(compiler + ["--version"], check=True,
                             capture_output=True, text=True).stdout.splitlines()[0]
    metadata = {"source_sha256": inputs, "compiler": version,
                "sanitizers": args.sanitize, "compile_command": command}
    (output / "inputs.json").write_text(json.dumps(metadata, indent=2) + "\n")
    subprocess.run(command, check=True)
    result = subprocess.run([str(executable)], capture_output=True, text=True)
    (output / "result.log").write_text(result.stdout + result.stderr)
    print(result.stdout, end="")
    print(result.stderr, end="", file=sys.stderr)
    result.check_returncode()


if __name__ == "__main__":
    main()
