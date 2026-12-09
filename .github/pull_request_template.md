## What this changes

<!-- One or two sentences. Link the run number(s) in RUNS.md. -->

## Type

- [ ] Study (prereg, engine, evaluator)
- [ ] Analysis / finding
- [ ] Data or ops
- [ ] Dashboard
- [ ] Docs / layout

## Integrity checks

- [ ] No frozen artifact edited in place (fixes go in a dated `ADDENDUM_*.md` with a new `*.sha256`)
- [ ] All relevant `*.sha256` manifests verify
- [ ] `python3 -I tools/validate_data.py` passes
- [ ] `RUNS.md` has a row for every run this PR records
