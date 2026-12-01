# Capturing an early Peridot boot failure

## Evidence from the first test

The first 6.18 test image reportedly restarted after about six to seven seconds.
Rooted ADB collection on the restored system found an empty `/sys/fs/pstore`, no
`SYSTEM_LAST_KMSG` DropBox record, and no `/proc/last_kmsg`. The running kernel was
`6.1.175-Kave-Cosmic`. Its dmesg is a log of that restored boot, not of the failed
6.18 boot. The boot reason `bootloader` does not identify a kernel panic or
watchdog reset.

The restored system successfully registered ramoops at `0xa7000000`, size 4 MiB.
The live DT uses a 2 MiB console buffer and 2 MiB pmsg buffer, with no separate
panic record area. Therefore, a `console-ramoops-*` file is the main expected
kernel evidence. Absence of `dmesg-ramoops-*` alone is not a failure of logging.

The stock system also exposes `/dev/block/by-name/oops` as a 16 MiB block
partition. Its vendor boot configuration uses `block2mtd` and `mtdoops` with
2 MiB records. The collector reads this partition into `oops.raw` without
erasing or writing it. A 6.18 diagnostic image must include `MTD`,
`MTD_BLOCK2MTD`, and `MTD_OOPS` before these command-line parameters can use
that backend:

```text
block2mtd.block2mtd=/dev/block/by-name/oops,2097152
mtdoops.mtddev=0 mtdoops.record_size=2097152 mtdoops.dump_oops=1
```

## Diagnostic image

`artifacts/peridot-boot-trace-20261201/boot-trace.img` is a header v4 repack of the
original test kernel, with this boot command line:

```text
ignore_loglevel loglevel=8 initcall_debug printk.time=1 printk.always_kmsg_dump=1 log_buf_len=4M panic=30
```

The kernel payload is unchanged. The image does not change `vendor_boot`, `dtbo`,
or the ramoops layout. Its unpacked kernel SHA-256 is
`ac0881b8e96d2857ef689b3c0e94cf41a9514dd8c943b62d9b62077d92355033`.
The diagnostic boot image SHA-256 is
`19a253efcb6cbfbd1d42d90f8bea123bad1877ed874e16e4b8bcdcf35942129e`.

`panic=30` asks the kernel to wait 30 seconds before a panic reboot. A hardware
watchdog or firmware reset can interrupt that delay, so reset timing is only a
clue. The parameters take effect only if the bootloader passes them to Linux.

## Capture procedure

Allow the Android Shell application to use root in KernelSU/SukiSU. Start the
collector on the host while Android is still connected:

```sh
python3 docs-worktree/porting/scripts/collect-boot-logs.py \
  logs/next-boot-trace --serial DEVICE_SERIAL --after-disconnect --wait 240
```

Enter bootloader fastboot, then run in a second terminal:

```sh
fastboot -s DEVICE_SERIAL boot artifacts/peridot-boot-trace-20261201/boot-trace.img
```

The collector waits for ADB to disconnect and return, then captures pstore first.
It also saves the current dmesg, live DT, running configuration, boot reasons,
and available archived last-kmsg records. Missing optional files are recorded
as failed captures. The output directory must be new for every attempt.

The attempt to enter fastboot with `adb reboot bootloader` during this session
returned to the installed Android system; the host did not send the diagnostic
`fastboot boot` command. If that repeats, enter fastboot manually with the device
keys before running the boot command.

For immediate collection after an already completed attempt:

```sh
python3 docs-worktree/porting/scripts/collect-boot-logs.py \
  logs/after-failure --serial DEVICE_SERIAL
```

Inspect the saved archive without modifying the device:

```sh
tar -tf logs/after-failure/pstore.tar
tar -xOf logs/after-failure/pstore.tar ./console-ramoops-0
```

Use the actual filename listed by `tar -tf`. Avoid additional reboots before
collection, because persistent buffers can be replaced by subsequent boots.

## When pstore remains empty

An empty pstore does not prove that the bootloader rejected the image. Linux may
have failed before ramoops registered, reserved memory may not have survived the
reset, or the restored system may have consumed the records. Persistent logging
must be checked against the DT actually supplied by the bootloader.

If the diagnostic image still leaves no record, capture through a verified
hardware UART/early console path or a supported bootloader/firmware RAM dump.
ADB logcat cannot record execution before Android has started adbd.

References: [ramoops](https://docs.kernel.org/admin-guide/ramoops.html) and
[kernel command-line parameters](https://docs.kernel.org/admin-guide/kernel-parameters.html).
