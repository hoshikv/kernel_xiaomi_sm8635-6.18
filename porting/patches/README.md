# Patch queues

Queues are empty at initialization. Add real reviewed `git format-patch` files
and list them in application order in `series`. Preserve upstream authorship and
record the legacy source commit, affected API/binding, dependency and validation
for each port. Do not apply the full vendor 6.1 diff to ACK 6.18 wholesale.

These directories organize review; changes on `main` remain ordinary Git commits.
