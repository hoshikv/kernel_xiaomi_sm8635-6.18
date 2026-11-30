#!/usr/bin/env bash
# Full, unfiltered branch ancestry. Never mirror-push or force-push.
set -euo pipefail
readonly TARGET_REPO=hoshikv/kernel_xiaomi_sm8635-6.18
readonly SOURCE=https://android.googlesource.com/kernel/common
readonly BRANCH=android17-6.18
readonly PIN=138c7acc83d7a377e26da64fa7ee9e4e869c70ef
[[ ${GITHUB_REPOSITORY:?} == "$TARGET_REPO" ]] || { echo 'Wrong destination repository'; exit 1; }
[[ $(gh api "repos/$TARGET_REPO" --jq .private) == true ]] || { echo 'Destination must be private'; exit 1; }
store="${RUNNER_TEMP:?}/ack-full.git"
git clone --bare --single-branch --no-tags --branch "$BRANCH" "$SOURCE" "$store"
cd "$store"
git cat-file -e "$PIN^{commit}"
[[ $(git rev-parse --is-shallow-repository) == false ]]
[[ -z $(git config --get extensions.partialClone || true) ]]
git fsck --connectivity-only --no-dangling "$PIN"
count=$(git rev-list --count "$PIN")
echo "Complete upstream ancestry: $count commits, pinned at $PIN"
git remote rename origin google
git remote add origin "https://github.com/$TARGET_REPO.git"
git config credential.helper '!f() { printf "username=x-access-token\npassword=%s\n" "$GH_TOKEN"; }; f'
git config pack.threads 2
git config pack.windowMemory 256m
git config user.name 'hoshikv'
git config user.email '307011371+hoshikv@users.noreply.github.com'
# Small incremental pushes avoid GitHub's per-push pack limit. This keeps every
# original object and SHA; the checkpoints do not squash or rewrite history.
python3 - "$PIN" <<'PY'
import subprocess, sys
pin = sys.argv[1]
ref = 'refs/heads/import-progress/android17-6.18'
commits = subprocess.check_output(['git', 'rev-list', '--first-parent', '--reverse', pin], text=True).splitlines()
existing = subprocess.check_output(['git', 'ls-remote', 'origin', ref], text=True).split()
start = 0
if existing:
    if existing[0] not in commits:
        raise SystemExit('Existing checkpoint is not on the pinned first-parent chain; refusing to overwrite')
    start = commits.index(existing[0]) + 1
for i in range(start, len(commits), 4000):
    j = min(i + 3999, len(commits) - 1)
    print(f'Push checkpoint {j+1}/{len(commits)}: {commits[j]}', flush=True)
    subprocess.run(['git', 'push', 'origin', f'{commits[j]}:{ref}'], check=True)
PY
git push origin "$PIN:refs/heads/upstream/android17-6.18"
remote_pin=$(git ls-remote origin refs/heads/upstream/android17-6.18 | cut -f1)
[[ $remote_pin == "$PIN" ]]
if [[ -z $(git ls-remote origin refs/heads/main) ]]; then
  # Overlay only our files onto the full upstream tree, with the pinned source
  # commit as parent. Do not merge the unrelated bootstrap root into Linux.
  git fetch --no-tags "${GITHUB_WORKSPACE:?}" "${GITHUB_SHA:?}:refs/heads/control-snapshot"
  export GIT_INDEX_FILE="$RUNNER_TEMP/peridot-import.index"
  git read-tree "$PIN"
  while IFS=$'\t' read -r metadata path; do
    read -r mode kind oid <<< "$metadata"
    [[ $kind == blob ]]
    git update-index --add --cacheinfo "$mode,$oid,$path"
  done < <(git ls-tree -r refs/heads/control-snapshot -- .github porting README.peridot.md)
  tree=$(git write-tree)
  commit=$(printf 'PORT: initialize isolated Peridot Android 17 / 6.18 port workspace\n\nUpstream: %s\n' "$PIN" | git commit-tree "$tree" -p "$PIN")
  git push origin "$commit:refs/heads/main"
fi
git fetch --no-tags origin refs/heads/main:refs/heads/verify-main
git merge-base --is-ancestor "$PIN" refs/heads/verify-main
git push origin --delete import-progress/android17-6.18
{
  echo '## Full-history import verified'
  echo "- Destination: $TARGET_REPO (private)"
  echo "- Source: $SOURCE / $BRANCH"
  echo "- Pinned commit: $PIN"
  echo "- Reachable upstream commits: $count"
  echo '- Shallow: false; partial clone: false'
  echo '- upstream/android17-6.18 matches the source SHA exactly'
  echo '- main descends from the pinned upstream commit'
  echo '- No source repository was modified'
} | tee "$GITHUB_STEP_SUMMARY"
