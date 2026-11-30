#!/usr/bin/env python3
"""Preserve small audit outputs without consuming Actions artifact storage."""
import base64
import hashlib
from pathlib import Path
import sys

directory = Path(sys.argv[1])
for name in ["summary.md", "audit.json", "config-symbols.csv", "module-dependencies.json"]:
    data = (directory / name).read_bytes()
    print(f"PORT_REPORT_START {name} {hashlib.sha256(data).hexdigest()}", flush=True)
    print(base64.encodebytes(data).decode("ascii"), end="", flush=True)
    print(f"PORT_REPORT_END {name}", flush=True)
