# Clock voltage-voting logic checks

This userspace harness compiles the actual current `vdd-class.c` and the
voltage callbacks from `clk-regmap.c`, using their actual data declarations.
Only Linux service APIs, device-tree nodes, clocks and regulators are stubbed.
The test code does not reimplement the voting or callback algorithms.

Set `TMPDIR` explicitly to an existing temporary directory on the work volume.
An explicit output directory outside the source tree is mandatory. From the
work-volume root, which contains the `source`, `out` and `tmp` directories:

```sh
export TMPDIR="$PWD/tmp"
python3 source/porting/tests/clock-vdd/run.py \
  --out "$PWD/out/clock-vdd-tests/ubsan" \
  --cc gcc --sanitize undefined
```

The runner derives the source root from its location and records every input's
SHA-256, compiler identity, sanitizer option and compile command in
`inputs.json`; it also saves the generated translation unit and `result.log`.
`--sanitize none` (the default), `undefined`, `address` and `address,undefined`
are available. Compiler availability and sanitizer support are host-dependent.

Checks cover independent-clock aggregation; prepare/unprepare; upward and
downward transitions; multi-rail acquisition failure; failed voltage releases
and the following intermediate raise; enable failure; rejected Fmax and class
levels; unchanged actual rate after a failed hardware change; retained votes
after CCF abort; explicit ARC supplier validation; absent suppliers; deferred
regulator acquisition cleanup; and idempotent proxy release.

A failed release retains its high vote and warns. ACK CCF subtree aborts lack
a post callback, so successful pre-change votes can also remain high until a
later successful transition or unprepare. Both are intentional safe overvotes,
not proof of power efficiency. This harness does not prove electrical values,
regulator-provider integration, rate-programming timing, race freedom, DT
schema correctness, bootability, or device operation. It must accompany
arm64 component/full-link checks and later authorized hardware tests.
