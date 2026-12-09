# STUDY 5 DISCOVERY (exploratory; touches NO trade outcomes / prices anywhere, only:
#  - settled `expiration_value`s read from the already-collected Study-3 candle archive
#    (`forecast/candles/*.json`, collected run 12, frozen/preregistered inputs), and
#  - PUBLIC station observations (Iowa Environmental Mesonet ASOS/METAR history service,
#    the same public feed family obs.py records live from aviationweather.gov/NWS).
# This respects CAPTURE_DATA3.md explicitly: "observations alone, and observations compared with
# Kalshi's settled values (expiration_value)" are allowed at ANY time before Study 4 is scored.
# Nothing joins observations to trades or prices. data/s4-maker-switch market/trade files are NOT read here.
#
# Question being quantified BEFORE ever spending another preregistration:
#   How big and how common is the PRELIMINARY-vs-FINAL information gap a public-observation trader
#   could have acted on, i.e. at each local-hour checkpoint h of the trading day:
#       G_h(event) = settled_EV - running_max_of_public_station_obs_so_far(h)
#   ...plus the boundary-flip structure (does the settled integer bucket differ from what the
#   best-public-running-impression implied?), because THAT is what ladder prices would react to.
#
# Outputs: console report (save verbatim to docs/raw-outputs/), one row per (city, date, checkpoint)
# in forecast/gapstudy/dayrows.jsonl (cached alongside METAR pulls). Everything is DISCOVERY-only;
# nothing here justifies trading decisions without a fresh pre-registration + fresh capture.
import json, os, sys, time, glob, collections, datetime as dt, urllib.request, csv, bisect

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CANDLES = f"{BASE}/forecast/candles"
OUTDIR = f"{BASE}/forecast/gapstudy"
os.makedirs(OUTDIR, exist_ok=True)
UA = {"User-Agent": "kalshi-research-gapstudy/0.1"}
# series -> (city tag, IEM station code); station map checked via each market's rules_primary 2026-11-20
STATIONS = {
    "KXHIGHNY":   ("NY",   "NYC"),
    "KXHIGHMIA":  ("MIA",  "MIA"),
    "KXHIGHLAX":  ("LAX",  "LAX"),
    "KXHIGHCHI":  ("CHI",  "MDW"),
    "KXHIGHTATL": ("TATL", "ATL"),
    "KXHIGHTDAL": ("TDAL", "DFW"),
    "KXHIGHTBOS": ("TBOS", "BOS"),
    "KXHIGHAUS":  ("AUS",  "AUS"),
}
# fixed STANDARD-time UTC offsets (hours); day windows are cut on this FIXED grid so DST never
# moves observations across the settlement day. Sensitivity vs civil-day handled downstream if needed.
STD_OFF = {"NY": -5, "MIA": -5, "TATL": -5, "TBOS": -5, "AUS": -5, "CHI": -6, "TDAL": -6, "LAX": -7}
TWC_START = dt.date(2026, 8, 14)      # TWC settlement era for these dailies (verified: partnership release + live series objects)

def fetch_metar(station, d0, d1):
    """Pull UTC tmpf history from IEM ASOS service (public NOAA-funded service), cached to CSV."""
    cache = f"{OUTDIR}/metar_{station}.csv"
    if os.path.exists(cache) and "--refetch" not in sys.argv:
        return open(cache)
    url = ("https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py"
           f"?station={station}&data=tmpf&year1={d0.year}&month1={d0.month}&day1={d0.day}"
           f"&year2={d1.year}&month2={d1.month}&day2={d1.day}&tz=Etc%2FUTC")
    last = None
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={**UA, "Accept": "text/csv"})
            with urllib.request.urlopen(req, timeout=60) as r:
                text = r.read().decode()
            open(cache, "w").write(text)
            print(f"[metar] {station}: {len(text.splitlines())} rows cached -> {cache}")
            return open(cache)
        except Exception as e:
            wait = 15 * (attempt + 1)
            print(f"[metar] {station} attempt {attempt+1} failed ({e}); sleeping {wait}s")
            last = e
            time.sleep(wait)
    raise RuntimeError(f"IEM fetch failed for {station}: {last}")

def load_events():
    """Settled EV master from Study-3 candle archive: one row per (series, date)."""
    ev_by_city_date = {}
    skipped_empty = 0
    for f in sorted(glob.glob(f"{CANDLES}/*.json")):
        stem = os.path.basename(f)[:-5]
        ser, dd = stem.rsplit("-", 1)
        if ser not in STATIONS:
            continue
        try:
            date = dt.datetime.strptime(dd, "%y%b%d").date()
        except ValueError:
            continue
        try:
            mobj = json.load(open(f)).get("markets") or []
        except Exception:
            continue
        vals = [m.get("expiration_value") for m in mobj]
        nums = []
        for v in vals:
            try: nums.append(float(v))
            except (TypeError, ValueError): pass
        if not len(nums):
            skipped_empty += 1; continue
        c = collections.Counter(nums)
        ev, n_mode = c.most_common(1)[0]
        if n_mode < 3 or len(c) > 3:     # inconsistent EVs inside one event: skip that day
            skipped_empty += 1; continue
        city = STATIONS[ser][0]
        ev_by_city_date[(city, date)] = ev
    return ev_by_city_date, skipped_empty

def main():
    print(f"=== GAPSTUDY discovery | {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M UTC} ===")
    print("DISCOVERY ONLY. Compares PUBLIC station observations with SETTLED expiration_values.")
    print("Touches no market prices and no trades. No prereg criteria defined here.\n")

    ev, skipped = load_events()
    total = len(ev)
    posttwc = sum(1 for (_, d) in ev if d >= TWC_START)
    print(f"candle-archive settled values: {total:,} city-days (post-Aug-14-2026: {posttwc:,}, "
          f"skipped empty/inconsistent: {skipped})")

    d0 = min(d for (_, d) in ev) - dt.timedelta(days=1)
    d1 = max(d for (_, d) in ev) + dt.timedelta(days=1)

    metar_arrays = {}
    for ser, (city, stn) in STATIONS.items():
        fh = fetch_metar(stn, d0, d1)
        rd = csv.DictReader(fh)
        ts, vs = [], []
        for r in rd:
            try:
                t = dt.datetime.strptime(r["valid"], "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc)
                v = float(r["tmpf"])
                if t.year > 2000 and r["tmpf"].strip() != "":
                    ts.append(t); vs.append(v)
            except Exception:
                continue
        fh.close()
        # sort + dedup by timestamp
        order = sorted(range(len(ts)), key=lambda i: ts[i])
        ts_sorted = [ts[i] for i in order]; vs_sorted = [vs[i] for i in order]
        ded_t, ded_v = [], []
        for t, v in zip(ts_sorted, vs_sorted):
            if ded_t and t == ded_t[-1]:
                ded_v[-1] = max(ded_v[-1], v)  # same-minute duplicates keep the max reading
            else:
                ded_t.append(t); ded_v.append(v)
        metar_arrays[city] = (ded_t, ded_v)
        span = f"{ded_t[0]:%Y-%m-%d %H:%MZ}..{ded_t[-1]:%Y-%m-%d %H:%MZ}" if ded_t else "-"
        print(f"[metar] {stn:>3} ({city:<4}): {len(ded_t):,} usable obs {span}")

    CHECKPOINTS = list(range(9, 24))       # local-std hours where the running impression freezes
    rowout = open(f"{OUTDIR}/dayrows.jsonl", "w")
    nrow = 0
    agg = collections.defaultdict(lambda: [collections.Counter(), 0])   # (city,h,twc)->[cnt,n]
    gap_list = collections.defaultdict(list)                           # (city,h,twc)->[G...]
    coverage = collections.Counter()
    all_rows = []

    for (city, date), E in sorted(ev.items()):
        arrs = metar_arrays.get(city)
        if not arrs or not arrs[0]:
            continue
        at, av = arrs
        off = STD_OFF[city]
        # Event day-window in UTC: local-STANDARD midnight == UTC - STD_OFF[city] shift.
        # e.g. EST: local-midnight is 05:00Z => lo = 00:00Z + (+5h) = datetime + timedelta(hours=-off)
        lo = dt.datetime(date.year, date.month, date.day, tzinfo=dt.timezone.utc) \
             + dt.timedelta(hours=-off)
        hi = lo + dt.timedelta(days=1)
        i0 = bisect.bisect_left(at, lo)
        i1 = bisect.bisect_left(at, hi)
        if i1 <= i0:
            continue
        curmax = None
        cki = 0                       # next checkpoint awaiting its freeze moment
        frozen = {}
        for i in range(i0, i1):
            v = av[i]
            if curmax is None or v > curmax:
                curmax = v
            lh = (at[i].hour + at[i].minute / 60.0 + off) % 24.0
            while cki < len(CHECKPOINTS) and lh >= CHECKPOINTS[cki]:
                frozen[CHECKPOINTS[cki]] = curmax    # state known at local hour h (obs before/at h)
                cki += 1
        while cki < len(CHECKPOINTS):                 # tail window without later obs
            frozen[CHECKPOINTS[cki]] = curmax
            cki += 1
        final_obs_max = curmax
        is_twc = date >= TWC_START
        coverage[(city, is_twc)] += 1
        for hck in CHECKPOINTS:
            rm = frozen[hck]
            G = E - rm
            cls = ("+1+" if G >= 1 else "+0" if G == 0 else
                   "e+" if 0 < G < 1 else "-m" if -1 < G < 0 else "-1")
            key = (city, hck, is_twc)
            agg[key][0][cls] += 1; agg[key][1] += 1
            gap_list[key].append(G)
            rowout.write(json.dumps(dict(city=city, date=str(date), ev=float(E), h=hck,
                                         rm=float(rm), g=float(G), cls=cls, twc=is_twc,
                                         daymax=float(final_obs_max))) + "\n")
            nrow += 1
    rowout.close()
    print(f"\ncheckpoint rows written: {nrow:,} ({OUTDIR}/dayrows.jsonl)")
    print("day coverage per city:", dict(sorted(coverage.items())))

    classes = ["-1", "-m", "+0", "e+", "+1+"]
    clabels = {"-1": "E<=RM-1", "-m": "-1<E<RM", "+0": "E==RM",
               "e+": "0<E<RM+1", "+1+": "E>=RM+1"}
    city_list = ["NY", "MIA", "LAX", "CHI", "TATL", "TDAL", "TBOS", "AUS"]
    print("\n==== HEADLINE TABLES: settled-vs-preliminary gap distribution, TWC-era days ====")
    print("At local(-std)-hour h a public-obs trader's best running-impression of the day's high")
    print("is RM(h) from public METAR obs; columns show where settled E ended up relative to RM.\n")

    def table(is_twc):
        label = "TWC era" if is_twc else "pre-TWC (NWS-era settle)"
        print(f"\n######## regime: {label}")
        for hck in [11, 13, 15, 16, 17, 18, 19, 20, 21, 22]:
            any_row = False
            rows_out = []
            for city in city_list:
                cnt, n = agg.get((city, hck, is_twc), (None, 0))
                if not n:
                    continue
                any_row = True
                gs = gap_list[(city, hck, is_twc)]
                import math
                mean_g = sum(gs) / len(gs)
                sd = math.sqrt(sum(x * x for x in gs) / len(gs) - mean_g * mean_g)
                rows_out.append((city, n, cnt, mean_g, sd))
            if not any_row:
                continue
            print(f"-- checkpoint h={hck:02d}")
            print(f"{'city':<6}{'ndays':>6}" + "".join(f"{clabels[c]:>11}" for c in classes)
                  + f"{'meanG':>8}{'sdG':>7}")
            for city, n, c, mg, sd in rows_out:
                print(f"{city:<6}{n:>6}" + "".join(f"{100*c[cl]/n:>10.1f}%" for cl in classes)
                      + f"{mg:>8.2f}{sd:>7.2f}")

    table(True)
    table(False)
    print("\nclass legend:", ", ".join(f"{k}: {clabels[k]}" for k in classes))
    print("'+1+' / '-1' = whole-degree surprise risk against the running impression;")
    print("'e+'/'-m' are sub-degree drifts: only matter when RM sits exactly on an integer ")
    print("boundary strike (note ladder semantics 'strictly greater' make exact-integer days special).\n")

    sdc = collections.Counter(); n_s = 0
    for line in open(f"{OUTDIR}/dayrows.jsonl"):
        r = json.loads(line)
        if r["h"] == 22:
            sdc[int(r["ev"]) - int(r["daymax"])] += 1; n_s += 1
    print(f"sampling sanity check (h==22 rows, all regimes pooled): settled_E vs FULL-DAY-OBS-MAX:")
    for k in sorted(sdc.keys()):
        print(f"  diff {int(k):+3d}: {sdc[k]:6d} ({100*sdc[k]/n_s:.2f}%)" )

    print(f"\nDONE {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M UTC}. Discovery lane only (no evidence claims).")

if __name__ == "__main__":
    main()
