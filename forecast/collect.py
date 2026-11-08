"""Collect everything the Kalshi-vs-forecast comparison needs. Cached and resumable: re-run to continue.

1. Kalshi settled events per city (buckets, strikes, result, official high = expiration_value)  -> events.jsonl
2. Kalshi hourly bid/ask candles per event, D-2 .. D+1                                         -> candles/<event>.json
3. Open-Meteo archived forecasts at each station, hourly temperature from the runs issued 1 and 2 days
   before (previous_day1 / previous_day2), in local STANDARD time like the NWS CLI day          -> fcst/<city>.json
"""
import json, os, sys, time, urllib.request, urllib.parse, datetime as dt
from pathlib import Path

OUT = Path(__file__).resolve().parent
K = "https://api.elections.kalshi.com/trade-api/v2"
UA = {"User-Agent": "kalshi-forecast-research/0.1"}
# series -> (station lat, lon, fixed LST offset tz)   stations from each series' rules (CLIxxx)
CITIES = {
    "KXHIGHNY":   (40.7790, -73.9693, "Etc/GMT+5"),   # Central Park
    "KXHIGHMIA":  (25.7906, -80.3164, "Etc/GMT+5"),   # Miami Intl
    "KXHIGHLAX":  (33.9382, -118.3866, "Etc/GMT+8"),  # LAX
    "KXHIGHCHI":  (41.7860, -87.7524, "Etc/GMT+6"),   # Midway
    "KXHIGHTATL": (33.6301, -84.4418, "Etc/GMT+5"),   # Atlanta Hartsfield
    "KXHIGHTDAL": (32.8998, -97.0403, "Etc/GMT+6"),   # DFW
    "KXHIGHTBOS": (42.3606, -71.0097, "Etc/GMT+5"),   # Logan
    "KXHIGHAUS":  (30.1945, -97.6699, "Etc/GMT+6"),   # Austin Bergstrom
}
GAP = 0.35  # seconds between Kalshi requests (~3/s, well under the public limit)


def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return json.load(r)
        except Exception as e:
            if i == tries - 1:
                raise
            time.sleep(3 * (i + 1) * (5 if "429" in str(e) else 1))


def events():
    path = OUT / "events.jsonl"
    have = set()
    if path.exists():
        have = {json.loads(l)["event_ticker"] for l in open(path)}
    f = open(path, "a"); n = 0
    for s in CITIES:
        cur = ""
        while True:
            q = {"series_ticker": s, "status": "settled", "limit": 200, "with_nested_markets": "true"}
            if cur: q["cursor"] = cur
            d = get(f"{K}/events?{urllib.parse.urlencode(q)}"); time.sleep(GAP)
            for e in d.get("events", []):
                if e["event_ticker"] in have:
                    continue
                ms = [{k: m.get(k) for k in ("ticker", "floor_strike", "cap_strike", "strike_type", "result",
                                             "expiration_value", "close_time", "open_time")} for m in e.get("markets", [])]
                f.write(json.dumps({"series": s, "event_ticker": e["event_ticker"], "markets": ms}) + "\n"); n += 1
            cur = d.get("cursor")
            if not cur or not d.get("events"):
                break
        print(f"  events {s} done", flush=True)
    f.close()
    print(f"events: +{n} new", flush=True)


def edate(ev):  # KXHIGHNY-26NOV07 -> date(2026, 11, 7)
    return dt.datetime.strptime(ev.rsplit("-", 1)[1], "%y%b%d").date()


SINCE = dt.date(2025, 9, 1)   # price history window (older events: extend later if useful)


def candles():
    """One file per event: {"markets": [meta...], "candles": {ticker: [hourly candle...]}, "tier": live|historical}.
    Live-tier events: one event-candlestick call. Historical tier (settled before Kalshi's cutoff): list the
    event's markets, then one candlestick call per market."""
    d = OUT / "candles"; d.mkdir(exist_ok=True)
    evs = [json.loads(l) for l in open(OUT / "events.jsonl")]
    evs = [e for e in evs if edate(e["event_ticker"]) >= SINCE]
    todo = [e for e in evs if not (d / f"{e['event_ticker']}.json").exists()]
    print(f"candles: {len(todo)} to fetch of {len(evs)} (since {SINCE})", flush=True)
    for i, e in enumerate(todo):
        D = edate(e["event_ticker"])
        a = int(dt.datetime(D.year, D.month, D.day, tzinfo=dt.timezone.utc).timestamp()) - 2 * 86400
        b = a + 4 * 86400
        try:
            if e["markets"]:
                r = get(f"{K}/series/{e['series']}/events/{e['event_ticker']}/candlesticks?start_ts={a}&end_ts={b}&period_interval=60")
                out = {"tier": "live", "markets": e["markets"],
                       "candles": dict(zip(r.get("market_tickers", []), r.get("market_candlesticks", [])))}
                time.sleep(GAP)
            else:
                ms = get(f"{K}/historical/markets?event_ticker={e['event_ticker']}&limit=50").get("markets", [])
                time.sleep(GAP)
                meta = [{k: m.get(k) for k in ("ticker", "floor_strike", "cap_strike", "strike_type", "result",
                                               "expiration_value", "close_time", "open_time")} for m in ms]
                cs = {}
                for m in meta:
                    cs[m["ticker"]] = get(f"{K}/historical/markets/{m['ticker']}/candlesticks?start_ts={a}&end_ts={b}"
                                          f"&period_interval=60").get("candlesticks", [])
                    time.sleep(GAP)
                out = {"tier": "historical", "markets": meta, "candles": cs}
        except Exception as ex:
            print(f"  fail {e['event_ticker']}: {ex}", flush=True); time.sleep(5); continue
        (d / f"{e['event_ticker']}.json").write_text(json.dumps(out))
        if i % 100 == 0:
            print(f"  {i}/{len(todo)} {time.strftime('%H:%M:%S')}", flush=True)


def forecasts():
    d = OUT / "fcst"; d.mkdir(exist_ok=True)
    evs = [json.loads(l) for l in open(OUT / "events.jsonl")]
    for s, (lat, lon, tz) in CITIES.items():
        ds = sorted(edate(e["event_ticker"]) for e in evs if e["series"] == s)
        if not ds:
            continue
        q = dict(latitude=lat, longitude=lon, timezone=tz, temperature_unit="fahrenheit",
                 hourly="temperature_2m_previous_day1,temperature_2m_previous_day2",
                 start_date=str(min(ds[0] - dt.timedelta(days=1), dt.date(2024, 8, 1))), end_date=str(ds[-1]))
        r = get("https://previous-runs-api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode(q))
        (d / f"{s}.json").write_text(json.dumps(r))
        print(f"  fcst {s}: {ds[0]} .. {ds[-1]}", flush=True)
        time.sleep(1)


if __name__ == "__main__":
    steps = sys.argv[1:] or ["events", "candles", "forecasts"]
    for s in steps:
        globals()[s]()
