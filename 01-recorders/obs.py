"""Live station-observation recorder for the Kalshi daily-high settlement stations.

Why: Kalshi temperature markets trade until one minute before the end of the day, but the day's high is usually set
mid-afternoon and is visible in live station reports hours before settlement (settlement: The Weather Company, at the
station named in each market's rules, e.g. CLINYC = Central Park). No earlier study recorded these observations.

Sources (public, no key):
  METAR  https://aviationweather.gov/api/data/metar  all stations in one call; hourly + specials; rawOb carries the
         T-group (tenths of a degree C) and the 6-hour max/min groups (1xxxx / 2xxxx)      -> obs_metar.jsonl
  NWS    https://api.weather.gov/stations/<id>/observations  the NWS feed of the same station  -> obs_nws.jsonl
Each row is written once (deduped on station + observation time) with the local receive time, so we can later
ask "what could a trader have known at time t".

Usage:  python3 obs.py <duration_s> [metar_interval_s=60] [nws_interval_s=300]     (run inside the data dir)
A restart resumes the original window (deadline persisted in .obs.deadline), like rec3.py.
"""
import json, os, sys, time, urllib.request, datetime as dt

# series -> settlement station (CLI code in each market's rules_primary, checked 2026-11-20 via the Kalshi API)
STATIONS = {"KXHIGHNY": "KNYC", "KXHIGHMIA": "KMIA", "KXHIGHLAX": "KLAX", "KXHIGHCHI": "KMDW",
            "KXHIGHTATL": "KATL", "KXHIGHTDAL": "KDFW", "KXHIGHTBOS": "KBOS", "KXHIGHAUS": "KAUS"}
UA = {"User-Agent": "kalshi-research-obs/0.1", "Accept": "application/geo+json, application/json"}
DUR = int(sys.argv[1]) if len(sys.argv) > 1 else 86400
METAR_INT = float(sys.argv[2]) if len(sys.argv) > 2 else 60
NWS_INT = float(sys.argv[3]) if len(sys.argv) > 3 else 300
IDS = ",".join(STATIONS.values())


def log(m): print(f"[{dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M:%S}Z] {m}", flush=True)


def get(url, tries=3):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return json.load(r)
        except Exception as e:
            if i == tries - 1: raise
            time.sleep(5 * (i + 1) * (6 if "429" in str(e) else 1))


def deadline():
    f = ".obs.deadline"
    if os.path.exists(f): return float(open(f).read())
    d = time.time() + DUR; open(f, "w").write(str(d)); return d


def load_seen(path, keyf):
    s = set()
    if os.path.exists(path):
        for l in open(path):
            try: s.add(keyf(json.loads(l)))
            except Exception: pass
    return s


def main():
    end = deadline()
    mkey = lambda r: (r["station"], r["obsTime"], r.get("rawOb"))
    nkey = lambda r: (r["station"], r["timestamp"])
    seen_m, seen_n = load_seen("obs_metar.jsonl", mkey), load_seen("obs_nws.jsonl", nkey)
    mf, nf = open("obs_metar.jsonl", "a"), open("obs_nws.jsonl", "a")
    nm = nn = err = 0; next_m = next_n = 0.0; last_log = time.time()
    log(f"start: stations={IDS} metar every {METAR_INT}s, nws every {NWS_INT}s, "
        f"{(end - time.time()) / 3600:.1f}h remaining, resumed metar={len(seen_m)} nws={len(seen_n)}")
    while time.time() < end:
        now = time.time()
        if now >= next_m:
            next_m = now + METAR_INT
            try:
                for o in get(f"https://aviationweather.gov/api/data/metar?ids={IDS}&format=json&hours=3"):
                    r = {"recv": time.time(), "station": o.get("icaoId"), "obsTime": o.get("obsTime"),
                         "reportTime": o.get("reportTime"), "type": o.get("metarType"), "temp": o.get("temp"),
                         "maxT": o.get("maxT"), "minT": o.get("minT"), "maxT24": o.get("maxT24"),
                         "rawOb": o.get("rawOb")}
                    if mkey(r) not in seen_m:
                        seen_m.add(mkey(r)); mf.write(json.dumps(r) + "\n"); nm += 1
                mf.flush()
            except Exception as e:
                err += 1; log(f"metar error: {e!r}")
        if now >= next_n:
            next_n = now + NWS_INT
            for st in STATIONS.values():
                try:
                    for f in get(f"https://api.weather.gov/stations/{st}/observations?limit=6")["features"]:
                        p = f["properties"]
                        r = {"recv": time.time(), "station": st, "timestamp": p.get("timestamp"),
                             "temp": (p.get("temperature") or {}).get("value"),
                             "qc": (p.get("temperature") or {}).get("qualityControl"),
                             "max24": (p.get("maxTemperatureLast24Hours") or {}).get("value"),
                             "raw": p.get("rawMessage")}
                        if nkey(r) not in seen_n:
                            seen_n.add(nkey(r)); nf.write(json.dumps(r) + "\n"); nn += 1
                except Exception as e:
                    err += 1; log(f"nws {st} error: {e!r}")
                time.sleep(0.5)
            nf.flush()
        if time.time() - last_log > 3600:
            last_log = time.time(); log(f"progress metar={nm} nws={nn} err={err} "
                                        f"remaining={(end - time.time()) / 3600:.1f}h")
        time.sleep(max(0.5, min(next_m, next_n) - time.time()))
    log(f"DONE metar={nm} nws={nn} err={err}")


if __name__ == "__main__":
    main()
