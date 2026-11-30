# Reports

`audit.py` writes `summary.md`, `audit.json`, `config-symbols.csv`, and
`module-dependencies.json` to the chosen output directory. The CI workflow keeps
the readable summary in the job summary and all four complete files in job logs
as base64 blocks with SHA-256 hashes. Optional artifact upload can be enabled
when manually dispatching the workflow and artifact storage quota is available.
No report constitutes build or boot certification.

`baseline-config-delta.md` records the initial explicit config-text comparison
using pinned snapshots. `initial/` holds the first complete hosted-runner
Kconfig/DTS audit captured from CI with matching content hashes. Generated
reports in that directory identify the precise source commit they scanned.
