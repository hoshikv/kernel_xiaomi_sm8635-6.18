# Kleaf workspace

Do this in a separate directory with enough storage, not in the small bootstrap
checkout. Authenticate Git for the private destination repo first.

```sh
repo init -u https://android.googlesource.com/kernel/manifest \
  -b 46a1a5274ff0b40419952c861a8958bba5f28cfc
mkdir -p .repo/local_manifests
# Copy porting/manifests/peridot.xml to .repo/local_manifests/peridot.xml
repo sync -c -j4
repo manifest -r -o resolved-manifest.xml
bash common/porting/scripts/build-baseline.sh "$PWD" "$PWD/out/peridot-baseline"
```

The manifest commit pins its layout; project revisions in it can still move.
Keep `resolved-manifest.xml` with each build. The local overlay intentionally
tracks this private repo's `main`; pin its full commit when reproducing a build.
The baseline helper refuses kernel changes outside the porting/workflow scaffold
relative to the locked ACK pin. Later device builds need a separate target.

The helper builds only the generic arm64 ACK baseline. Legacy Qualcomm vendor
modules and board DTBs are not automatically wired into that target.
