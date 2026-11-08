# Postmortem — how the capture was lost

## Timeline
| time (UTC) | event |
|---|---|
| 2026-09-21 14:51 | study begins |
| 15:30 | 24h capture launched under `caffeinate`, `/loop` every 2h |
| 17:07 | analysis tick — 12,091 books, 3,944 trades, 16 markets, 1.76h span |
| 18:35 | last good checkpoint — 3.2h / 13%, 6,608 trades at 2,050/hr |
| 19:07 | **claude.ai session limit reached** |
| 20:37 | `UNKNOWN_CERTIFICATE_VERIFICATION_ERROR` |
| 21:13 | same |
| 23:52 | loop tick fired, never reported |
| 2026-09-22 ~08:00 | `/private/tmp` cleared — all capture data destroyed |

## Root cause
Everything lived in the **session scratchpad** under
`/private/tmp/claude-501/<session-id>/scratchpad`. Session tmp directories are swept.
Both recorders (`rec3.py`, `xsec.py`) and all three capture files
(`books.jsonl`, `trades.jsonl`, `xsec.jsonl`) went with it. Nothing was ever written
outside tmp. ~6 hours of orderflow, unrecoverable.

The network errors did not cause the data loss — they stopped the *analysis* from
reporting. The tmp sweep is what destroyed the data, and it would have happened
regardless of the network.

## What survived, and why
The Claude Code transcript (`ff95d345-….jsonl`, 1.7 MB) retained every tool call
and every tool result. All five scripts were recovered verbatim from heredocs, and
all analysis output was recovered from tool results. **The conclusions survived; the
data did not.**

## Changes for any rerun
1. **Never capture into the scratchpad.** Write to `~/Development/kalshi/data/`.
2. **Checkpoint the analysis, not just the raw feed** — append each tick's summary
   to a durable `leaks_history.jsonl` outside tmp.
3. **Make the recorder restartable.** It should resume onto an existing file rather
   than assume a fresh run, so an interruption costs minutes rather than everything.
4. **Don't couple the capture's survival to the session's survival.** The recorder
   ran under `caffeinate`/`nohup` but in a directory owned by the session lifecycle,
   which defeated the point.
