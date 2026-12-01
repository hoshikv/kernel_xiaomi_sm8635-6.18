#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Build only the ACK tree's host DTC and fdtoverlay; no kernel configuration needed.
set -eu
if [ "$#" -ne 1 ]; then
    printf 'Usage: %s ABSOLUTE_OUTPUT_DIRECTORY\n' "$0" >&2
    exit 2
fi
case "$1" in
    /*) ;;
    *) printf 'Output directory must be absolute\n' >&2; exit 2 ;;
esac
script_dir=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
kernel_dir=$(CDPATH='' cd -- "$script_dir/../.." && pwd)
src="$kernel_dir/scripts/dtc"
out="$1"
mkdir -p "$out"
out=$(CDPATH='' cd -- "$out" && pwd)
case "$out/" in
    "$kernel_dir/"*) printf 'Use an output directory outside the source tree\n' >&2; exit 2 ;;
esac
bison -d -o "$out/dtc-parser.tab.c" "$src/dtc-parser.y"
flex -o "$out/dtc-lexer.lex.c" "$src/dtc-lexer.l"
cc -std=gnu11 -O2 -DNO_YAML -I"$src" -I"$src/libfdt" -I"$out" \
    -o "$out/dtc" \
    "$src/dtc.c" "$src/flattree.c" "$src/fstree.c" "$src/data.c" \
    "$src/livetree.c" "$src/treesource.c" "$src/srcpos.c" "$src/checks.c" \
    "$src/util.c" "$out/dtc-lexer.lex.c" "$out/dtc-parser.tab.c"
cc -std=gnu11 -O2 -DNO_YAML -I"$src" -I"$src/libfdt" \
    -o "$out/fdtoverlay" "$src/fdtoverlay.c" "$src/util.c" \
    "$src/libfdt/fdt.c" "$src/libfdt/fdt_ro.c" "$src/libfdt/fdt_wip.c" \
    "$src/libfdt/fdt_sw.c" "$src/libfdt/fdt_rw.c" "$src/libfdt/fdt_strerror.c" \
    "$src/libfdt/fdt_empty_tree.c" "$src/libfdt/fdt_addresses.c" \
    "$src/libfdt/fdt_overlay.c"
"$out/dtc" --version
printf 'Built ACK host tools in %s\n' "$out"
