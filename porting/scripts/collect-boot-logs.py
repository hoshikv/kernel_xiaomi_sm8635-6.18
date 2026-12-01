#!/usr/bin/env python3
"""Collect Peridot crash evidence over rooted ADB without modifying the device."""

import argparse
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import time


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New directory for captured logs")
    parser.add_argument("--serial", required=True, help="ADB device serial")
    parser.add_argument("--after-disconnect", action="store_true")
    parser.add_argument("--wait", type=int, default=180, help="Connection timeout in seconds")
    args = parser.parse_args()
    adb = ["adb", "-s", args.serial]
    deadline = time.monotonic() + args.wait

    def connected():
        try:
            result = subprocess.run(adb + ["get-state"], capture_output=True,
                                    text=True, timeout=3)
            return result.returncode == 0 and result.stdout.strip() == "device"
        except subprocess.TimeoutExpired:
            return False

    def wait_for(predicate, message):
        print(message, flush=True)
        while not predicate():
            if time.monotonic() >= deadline:
                raise SystemExit("Connection timeout; no crash logs collected")
            time.sleep(0.5)

    if args.after_disconnect:
        wait_for(lambda: not connected(), "Waiting for the current ADB connection to disconnect")
    wait_for(connected, "Waiting for Android or recovery ADB")
    root = subprocess.run(adb + ["shell", "su -c id"], capture_output=True,
                          text=True, timeout=15)
    if root.returncode or "uid=0(" not in root.stdout:
        raise SystemExit("ADB shell has no root grant; allow Shell in the root manager")

    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    jobs = {
        "pstore.tar": "tar -C /sys/fs/pstore -cf - .",
        "pstore-list.txt": "ls -la /sys/fs/pstore",
        # The stock Peridot image uses this block partition through block2mtd
        # and mtdoops. Read it only; never erase or write the device.
        "oops-info.txt": (
            "set -- /dev/block/by-name/oops; ls -l \"$1\"; "
            "blockdev --getsize64 \"$1\"; grep 'block2mtd.*oops' /proc/mtd"
        ),
        "oops.raw": (
            "dev=/dev/block/by-name/oops; size=$(blockdev --getsize64 \"$dev\" 2>/dev/null) || exit 1; "
            "test \"$size\" -gt 0 -a \"$size\" -le 67108864 || exit 1; "
            "count=$(( (size + 1048575) / 1048576 )); "
            "dd if=\"$dev\" bs=1M count=\"$count\" status=none"
        ),
        "current-dmesg.txt": "dmesg -r",
        "device-state.txt": (
            "uname -a; cat /proc/uptime; cat /proc/cmdline; cat /proc/bootconfig; "
            "getprop ro.boot.bootreason; getprop sys.boot.reason; "
            "getprop sys.boot_completed; cat /proc/mounts"
        ),
        "running-fdt.dtb": "cat /sys/firmware/fdt",
        "running-config.gz": "cat /proc/config.gz",
        "last-kmsg.txt": "cat /proc/last_kmsg",
        "archived-last-kmsg.txt": "cat /data/debugging/last_kmsg.txt",
        "dropbox-last-kmsg.txt": "dumpsys dropbox --print SYSTEM_LAST_KMSG",
    }
    manifest = {"device_serial": args.serial, "root": root.stdout.strip(), "captures": {}}
    for name, script in jobs.items():
        dest = output / name
        with dest.open("wb") as stdout, (output / (name + ".stderr")).open("wb") as stderr:
            try:
                result = subprocess.run(adb + ["shell", "-T", "su -c " + shlex.quote(script)],
                                        stdout=stdout, stderr=stderr, timeout=25)
                status = result.returncode
            except subprocess.TimeoutExpired:
                status = "timeout"
        data = dest.read_bytes()
        manifest["captures"][name] = {
            "status": status, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()
        }
        (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        print(f"{name}: {len(data)} bytes, status={status}", flush=True)
    print(f"Saved to {output}", flush=True)


if __name__ == "__main__":
    main()
