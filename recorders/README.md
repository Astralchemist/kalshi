# Recorders

Recovered verbatim from the session transcript. **Not re-tested since recovery** —
they ran successfully on 2026-09-21 but have not been executed from this directory.

## rec3.py — orderbook + trade recorder (77 lines)
Threaded; the threading is what lifted trade capture from ~619/hr to ~2,050/hr by
picking up markets a serial loop was missing.

```
caffeinate -i nohup python3 rec3.py 86400 1.0 10 5 >> rec3.log 2>&1 &
#                                   secs  int  ?  ?
```
Writes `books.jsonl`, `trades.jsonl`.

## xsec.py — cross-section snapshot sampler (32 lines)
```
caffeinate -i nohup python3 xsec.py 86400 30 >> xsec.log 2>&1 &
#                                   secs  interval
```
Writes `xsec.jsonl`. Captured 106 snapshots over 84.4 min at 30s spacing.

## Before rerunning
Change the output paths — these wrote into the session scratchpad, which is why
the original data is gone. See `../docs/reference/postmortem.md`.
