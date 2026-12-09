"""Data validation + manifest for every Kalshi dataset. Re-runnable; writes DATA_MANIFEST.tsv and prints a report.

    python3 -I tools/validate_data.py            # full (hashes frozen files)
    python3 -I tools/validate_data.py --nohash   # skip sha256 (fast)

SAFE ON SEALED DATA: for data/s2-yes-side (holdout sealed by studies/02-yes-side/CAPTURE_7D_SPLIT.md) and forecast/candles (frozen
PREREGISTERED_forecast_vs_market.md) this reports structure, counts and timestamps only. It never reads prices
against outcomes, never computes markout, never compares candles with forecasts.
"""
import json, sys, hashlib, collections, datetime as dt, glob, os
from pathlib import Path

R = Path(__file__).resolve().parent.parent
HASH = "--nohash" not in sys.argv
rows, problems = [], []


def sha(p):
    if not HASH: return "-"
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()


def iso(t): return dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S") if t else "-"


def pct(t): return dt.datetime.strptime(t.replace("Z", "")[:26], "%Y-%m-%dT%H:%M:%S.%f" if "." in t else "%Y-%m-%dT%H:%M:%S") \
    .replace(tzinfo=dt.timezone.utc).timestamp()


def jsonl(path, tskey, live, key=None, gap_warn=600):
    """Parse every line; report bad lines, ts span, largest gap, duplicates by key, distinct tickers."""
    n = bad = dup = 0; ts = []; seen = set(); tk = set()
    with open(path) as f:
        for l in f:
            n += 1
            try: r = json.loads(l)
            except Exception: bad += 1; continue
            t = r.get(tskey)
            if isinstance(t, str): t = pct(t)
            if t: ts.append(t)
            tk.add(r.get("tk"))
            if key:
                k = r.get(key)
                if k in seen: dup += 1
                seen.add(k)
    ts.sort()
    gap = max((b - a for a, b in zip(ts, ts[1:])), default=0)
    note = f"tickers={len(tk)} bad_lines={bad} dup_{key}={dup} max_gap_s={gap:.0f}" if key else \
        f"tickers={len(tk)} bad_lines={bad} max_gap_s={gap:.0f}"
    # the last line of a LIVE file may be half-written; only flag bad lines beyond that
    if bad > (1 if live else 0): problems.append(f"{path.relative_to(R)}: {bad} unparseable lines")
    if gap > gap_warn: problems.append(f"{path.relative_to(R)}: gap of {gap/60:.1f} min in timestamps")
    rows.append((str(path.relative_to(R)), "LIVE" if live else "frozen", os.path.getsize(path), n,
                 iso(ts[0] if ts else None), iso(ts[-1] if ts else None), "-" if live else sha(path), note))


def flat(path, n, first, last, note, live=False):
    rows.append((str(path.relative_to(R)), "LIVE" if live else "frozen", os.path.getsize(path), n, first, last,
                 "-" if live else sha(path), note))


# ---- orderflow captures ----
print("== orderflow captures")
for d, live in (("data/s1-orderflow", False), ("data/s2-yes-side", True)):
    for name, tsk, key, gw in (("books.jsonl", "ts", None, 600), ("trades.jsonl", "ct", "id", 3600),
                               ("xsec.jsonl", "ts", None, 600)):
        p = R / d / name
        if p.exists(): jsonl(p, tsk, live, key, gw)
    for p in sorted((R / d).glob("*.deadline")):
        v = float(p.read_text().strip()); flat(p, 1, iso(v), "-", "recorder deadline (UTC)", live)

# ---- forecast-vs-market inputs ----
print("== forecast inputs")
F = R / "forecast"
ev = [json.loads(l) for l in open(F / "events.jsonl")]
ser = collections.Counter(e["series"] for e in ev)
dupev = len(ev) - len({e["event_ticker"] for e in ev})
live_m = sum(1 for e in ev if e["markets"])
flat(F / "events.jsonl", len(ev), "-", "-", f"series={dict(ser)} dup={dupev} events_with_nested_markets={live_m} "
     "(older events are archived; their buckets+results come from candles/*.json, which compare.py uses)")

def edate(t): return dt.datetime.strptime(t.rsplit("-", 1)[1], "%y%b%d").date()
want = {e["event_ticker"] for e in ev if dt.date(2025, 9, 1) <= edate(e["event_ticker"]) <= dt.date(2026, 11, 7)}
have = {Path(p).stem for p in glob.glob(str(F / "candles" / "*.json"))}
collecting = any("collect.py" in open(f"/proc/{p}/cmdline").read() for p in os.listdir("/proc") if p.isdigit()
                 and os.path.exists(f"/proc/{p}/cmdline"))
empty = 0; nowin = []
for t in have:
    try:
        d = json.load(open(F / "candles" / f"{t}.json"))
        if not d.get("candles"): empty += 1
        if sum(m.get("result") == "yes" for m in d.get("markets", [])) != 1:
            nowin.append(f"{t} results={sorted({str(m.get('result')) for m in d.get('markets', [])})}")
    except Exception:
        problems.append(f"candles/{t}.json unreadable")
for x in nowin: problems.append(f"candles: no single YES bucket -> compare.py drops it: {x}")
miss = want - have
rows.append(("forecast/candles/", "LIVE" if collecting else "frozen", sum(os.path.getsize(F / "candles" / f"{t}.json")
             for t in have), len(have), "-", "-", "-",
             f"in-window events={len(want)} missing={len(miss)} extra={len(have - want)} empty_candle_sets={empty} no_single_winner={len(nowin)}"
             + (" (download still running)" if collecting else "")))
if miss and not collecting: problems.append(f"candles: {len(miss)} in-window events have no candle file")

for p in sorted((F / "fcst").glob("*.json")):
    h = json.load(open(p))["hourly"]; n = len(h["time"])
    nul = {k: sum(v is None for v in h[k]) for k in h if k != "time"}
    flat(p, n, h["time"][0], h["time"][-1], f"hourly nulls={nul}")

for p in sorted((F / "cli").glob("*.json")):
    r = json.load(open(p)).get("results", [])
    hi = [x for x in r if isinstance(x.get("high"), (int, float))]
    flat(p, len(r), r[0]["valid"] if r else "-", r[-1]["valid"] if r else "-", f"days_with_numeric_high={len(hi)}")

# ---- pre-registration hash checks ----
print("== pre-registration hashes")
for hf, base in ((R / "studies/02-yes-side/capture7d.sha256", R), (R / "forecast/prereg.sha256", R)):
    for l in open(hf):
        h, name = l.split()
        ok = hashlib.sha256(open(base / name, "rb").read()).hexdigest() == h
        print(f"  {'OK  ' if ok else 'FAIL'} {hf.relative_to(R)} :: {name}")
        if not ok: problems.append(f"HASH MISMATCH {name} (listed in {hf.relative_to(R)})")

with open(R / "DATA_MANIFEST.tsv", "w") as f:
    f.write(f"# generated {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M UTC} by tools/validate_data.py\n")
    f.write("path\tstate\tbytes\trows\tfirst\tlast\tsha256\tchecks\n")
    for r in rows: f.write("\t".join(map(str, r)) + "\n")
for r in rows: print(f"  {r[1]:6} {r[0]:40} rows={r[3]:>9}  {r[4]} -> {r[5]}  {r[7]}")
print("\nPROBLEMS:" if problems else "\nPROBLEMS: none", *(f"\n  - {p}" for p in problems))
