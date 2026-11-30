#!/usr/bin/env bash
set -euo pipefail
[[ $# -ge 1 && $# -le 2 ]] || { echo "Usage: $0 ACK_WORKSPACE [DIST_DIR]" >&2; exit 2; }
workspace=$(realpath "$1")
common="$workspace/common"
[[ -x "$workspace/tools/bazel" && -f "$common/porting/sources.lock.json" ]] || {
  echo 'Use a synced ACK repo/Kleaf workspace with this repository at common/' >&2; exit 1;
}
pin=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["sources"]["android_common"]["commit"])' "$common/porting/sources.lock.json")
git -C "$common" merge-base --is-ancestor "$pin" HEAD
# Refuse tracked kernel modifications (including the index and working tree).
for revision in HEAD ''; do
  args=(diff --exit-code "$pin")
  [[ -z "$revision" ]] || args+=("$revision")
  git -C "$common" "${args[@]}" -- . ':!porting' ':!.github' ':!README.peridot.md' >/dev/null || {
    echo 'Kernel differs from locked ACK; this helper is baseline-only.' >&2; exit 1;
  }
done
[[ -z $(git -C "$common" ls-files --others --exclude-standard -- . ':!porting' ':!.github' ':!README.peridot.md') ]] || {
  echo 'Untracked files outside the scaffold can affect the baseline build.' >&2; exit 1;
}
[[ -z $(git -C "$common" diff --name-only --cached -- . ':!porting' ':!.github' ':!README.peridot.md') ]] || {
  echo 'Staged kernel changes are not allowed in a baseline build.' >&2; exit 1;
}
dist=$(realpath -m "${2:-$workspace/out/peridot-baseline}")
mkdir -p "$dist"
cd "$workspace"
repo manifest -r -o "$dist/resolved-manifest.xml"
python3 common/porting/scripts/validate.py
# ACK selects its pinned Clang/Rust tools; no legacy compiler/config injection.
tools/bazel run //common:kernel_aarch64_dist -- --dist_dir="$dist"
