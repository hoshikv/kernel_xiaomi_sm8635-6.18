# Reports

`audit.py` writes `summary.md`, `audit.json`, `config-symbols.csv`, and
`module-dependencies.json` to the chosen output directory. The CI workflow uploads
those files as `peridot-port-audit`. No report means build or boot certification.

`baseline-config-delta.md` records the initial explicit config-text comparison
using pinned snapshots. A full Kconfig/DTS scan is generated on the hosted runner,
which has the actual target source tree.
