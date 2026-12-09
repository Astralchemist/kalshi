# Contributing

This repo is a research record, not a library. Its value is that every claim is reproducible and every
hypothesis was frozen before the data that tests it was seen. Please keep it that way.

## House rules

1. **Pre-register before you look.** A new study gets a `studies/NN-name/` directory with a `PREREGISTERED_*.md`
   (hypothesis, exact decision rule, thresholds, sample floors, stop rule) and a frozen evaluator, both hashed into
   `prereg.sha256` *before* any data for it is captured. Discovery on already-seen data is labelled "not evidence".
2. **Freeze the evaluator.** Once a study launches, the engine and evaluator are read-only. Fixes go in a dated
   `ADDENDUM_*.md` and a new `*.sha256`; the old manifest is kept and marked SUPERSEDED.
3. **Score once.** The holdout is read exactly once, by the frozen evaluator, at window close. No tuning after.
4. **Record every run.** Every capture, analysis pass and scoring goes in `RUNS.md` with code, data, output and
   verdict. Negative results stay in `docs/findings/`.
5. **Verify before you trust.** `python3 -I tools/validate_data.py` and `shasum -a 256 -c` on the relevant
   `*.sha256` must pass before any number is quoted.

## Layout

- `docs/premise`, `docs/findings`, `docs/reference`, `docs/raw-outputs` — the written record.
- `recorders/`, `analysis/`, `forecast/`, `tools/` — capture and analysis code.
- `studies/NN-name/` — one directory per pre-registered study (prereg, evaluator, hashes).
- `ops/` — systemd units and status scripts.
- `data/` — all tapes (`s1-*`…`s4-*` for studies, `lp1`…`lp4` for live-paper). Old top-level names
  (`data2`, `datap`, …) are kept as symlinks.

## Data

Raw tapes are not committed (too large). `DATA_MANIFEST.tsv` records sizes, row counts and hashes;
`tools/validate_data.py` checks them. Re-capture with the recorders if you need the data locally.
