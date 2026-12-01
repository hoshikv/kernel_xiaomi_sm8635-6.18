#!/usr/bin/env bash
# Syntax/link-input smoke check, not an ACK release or bootability test.
set -euo pipefail
[[ $# == 1 && $1 == /* ]] || { echo 'Usage: check-components.sh ABSOLUTE_OUT_DIR' >&2; exit 2; }
source_dir=$(cd -- "$(dirname -- "$0")/../.." && pwd)
mkdir -p "$1"
out=$(cd -- "$1" && pwd)
[[ "$out/" != "$source_dir/"* ]] || { echo 'Output must be outside the source tree' >&2; exit 2; }
[[ "$source_dir$out" != *' '* ]] || { echo 'Use a mount alias without spaces for Kbuild' >&2; exit 2; }
mkdir -p "$out/tmp"
export TMPDIR="$out/tmp"
cd "$source_dir"
args=(O="$out" ARCH=arm64 LLVM=1 HOSTCC=gcc HOSTCXX=g++)
make "${args[@]}" gki_defconfig
# This is an explicitly modified test config. Never call it a GKI release config.
scripts/config --file "$out/.config" -e ARCH_QCOM -e COMMON_CLK_QCOM \
  -e PINCTRL_MSM -m PINCTRL_CLIFFS -m SM_GCC_CLIFFS
make "${args[@]}" olddefconfig
for setting in ARCH_QCOM=y COMMON_CLK_QCOM=y PINCTRL_MSM=y PINCTRL_CLIFFS=m SM_GCC_CLIFFS=m; do
  grep -qx "CONFIG_$setting" "$out/.config" || { echo "Unresolved test config: $setting" >&2; exit 1; }
done
make "${args[@]}" W=1 -j"${JOBS:-6}" \
  drivers/pinctrl/qcom/pinctrl-cliffs.o drivers/pinctrl/qcom/pinctrl-msm.o \
  drivers/pinctrl/qcom/pinctrl-sm8650.o drivers/clk/qcom/gcc-cliffs.o \
  drivers/clk/qcom/vdd-class.o drivers/clk/qcom/clk-regmap.o \
  drivers/clk/qcom/clk-rcg2.o drivers/clk/qcom/clk-branch.o \
  drivers/clk/qcom/clk-alpha-pll.o drivers/clk/qcom/reset.o \
  drivers/clk/qcom/gcc-sm8650.o
OUT_DIR="$out" python3 - <<'PY'
import hashlib, json, os, pathlib, subprocess
out=pathlib.Path(os.environ['OUT_DIR'])
objects=['drivers/pinctrl/qcom/pinctrl-cliffs.o','drivers/pinctrl/qcom/pinctrl-msm.o',
'drivers/pinctrl/qcom/pinctrl-sm8650.o','drivers/clk/qcom/gcc-cliffs.o',
'drivers/clk/qcom/vdd-class.o','drivers/clk/qcom/clk-regmap.o',
'drivers/clk/qcom/clk-rcg2.o','drivers/clk/qcom/clk-branch.o',
'drivers/clk/qcom/clk-alpha-pll.o','drivers/clk/qcom/reset.o','drivers/clk/qcom/gcc-sm8650.o']
report={'test':'arm64 W=1 component compilation', 'target_compiler':subprocess.check_output(['clang','--version'],text=True).splitlines()[0],
'host_compiler':subprocess.check_output(['gcc','--version'],text=True).splitlines()[0],
'config_sha256':hashlib.sha256((out/'.config').read_bytes()).hexdigest(),
'objects':{n:hashlib.sha256((out/n).read_bytes()).hexdigest() for n in objects},
'limitations':['Not pinned ACK release tooling.','No final vmlinux/module link or modpost.','No on-device load or boot test.']}
inputs=[pathlib.Path(n).with_suffix('.c') for n in objects]
inputs += [pathlib.Path(n) for n in ['drivers/clk/qcom/clk-alpha-pll.h',
'drivers/clk/qcom/clk-regmap.h','drivers/clk/qcom/clk-branch.h',
'drivers/clk/qcom/clk-rcg.h','drivers/clk/qcom/reset.h',
'drivers/clk/qcom/vdd-class.h','drivers/clk/qcom/vdd-level.h',
'drivers/pinctrl/qcom/pinctrl-msm.h','include/linux/pinctrl/qcom-pinctrl.h',
'include/dt-bindings/clock/qcom,gcc-cliffs.h']]
report['source_files_sha256']={str(n):hashlib.sha256(n.read_bytes()).hexdigest() for n in inputs}
config=(out/'.config').read_text()
report['rust_enabled']='CONFIG_RUST=y' in config.splitlines()
report['rust_binder_enabled']=any(x in config.splitlines() for x in ['CONFIG_ANDROID_BINDER_IPC_RUST=y','CONFIG_ANDROID_BINDER_IPC_RUST=m'])

(out/'component-report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
PY
