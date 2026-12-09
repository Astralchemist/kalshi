# EXPLORATORY, POST-HOC (2026-11-20). Runs AFTER runs 15-17: the holdout is spent, so NOTHING here is
# confirmatory evidence. Purpose: quantify the ECONOMICS/FEASIBILITY envelope of the legitimate-strategy
# classes this repo has been circling (resting maker, fast flatten, fee-aware, inventory-capped),
# by replaying REAL recorded trades/books as the fill opportunity stream.
#
# Method (deliberately close to confluence_explore.py run 17, so numbers stay comparable):
#   - Join each data/s2-yes-side trade to the last book strictly BEFORE it (pre-trade, no look-ahead) -> rule gating,
#     and to the first book within +30s AFTER ts+300 -> the 300s markout exit (same convention as
#     PREREGISTERED_yes_side.md / confluence_explore.py: pnl=(yp-mid300)*100c for YES-taker fills,
#     (mid300-yp)*100c for NO-taker fills; + = maker wins).
#   - A trade "qualifies" for a simulated maker when it meets the rule predicate. We then assume we
#     captured SHARE of its contracts at the print price, subject to a live inventory cap CAP
#     (max concurrent open contracts; each lot releases and marks to mid at entry_ts+300s).
#     Block trades never qualify. Queue assumptions are OPTIMISTIC (front-of-queue fills); P&L uses
#     real print prices vs real post-trade books, which partially offsets the optimism.
#   - Fees: Kalshi-style COST_A*p*(1-p) $/contract charged to the maker, reported two ways:
#     net_lo = gross minus aggregate formula fees; net_hi = gross plus the $0.01-per-order FLOOR
#     applied to every fill order (Kalshi rounds UP to $0.01/order), bracketing true costs.
#   - Event-cluster bootstrap over events -> CI on mean cents/contract (repo convention).
#
# Rules are POST-HOC picks from run 17's top repeating cells (stated openly). Any future claim needs a
# fresh pre-registration + fresh capture (repo convention). NOT EVIDENCE for any edge.
import json, bisect, collections, datetime as dt, os, sys, time, heapq, csv
from statistics import NormalDist
import numpy as np

D      = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/kalshi/data/s2-yes-side")
COST_A = float(os.environ.get("COST_A", "0.07"))     # Kalshi fee coefficient, $/contract max at p=.5
H      = int(os.environ.get("H", "300"))            # flatten horizon seconds (matches all studies)
T0F    = float(os.environ.get("T0F", "4"))          # DISC/HOLD split at T0+4d (same as run 16)
SEED   = int(os.environ.get("SEED", "20261120")); rng = np.random.default_rng(SEED)
SHARES = [float(x) for x in os.environ.get("SHARES", "0.10 0.33 1.00").split()]
CAPS   = [int(x) for x in os.environ.get("CAPS", "200 1000").split()]
NB     = int(os.environ.get("NB", "2000"))

def pt(s):
    s = s.replace("Z", "")
    for f in ("%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S"):
        try: return dt.datetime.strptime(s, f).replace(tzinfo=dt.timezone.utc).timestamp()
        except ValueError: pass
    return None

print(f"=== EXPLORATORY exp_economics replay | {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M UTC} ===")
print(f"data={D} cost_a={COST_A} H={H}s split=T0+{T0F}d seed={SEED}")
print(f"shares={SHARES} caps={CAPS} NB={NB} | POST-HOC on spent data -> NOT EVIDENCE\n")

# ---------- load books ----------
t_load = time.time()
B = collections.defaultdict(list)
for l in open(f"{D}/books.jsonl"):
    b = json.loads(l)
    B[b["tk"]].append((b["ts"], b["bb"], b["ba"]))
IDX = {}
for k, v in B.items():
    v.sort(); IDX[k] = [r[0] for r in v]
T0 = min(v[0][0] for v in B.values()); TEND = max(v[-1][0] for v in B.values())
HOLD = T0 + T0F * 86400
nbook = sum(len(v) for v in B.values())
print(f"books: {nbook:,} rows, {len(B)} tickers, span {(TEND-T0)/3600:.1f}h ({time.time()-t_load:.0f}s)")

def book_pre(tk, t):
    v = B.get(tk)
    if v is None: return None
    i = bisect.bisect_left(IDX[tk], t) - 1
    return v[i] if i >= 0 else None

def book_at_or_after(tk, t, tol=30.0):
    v = B.get(tk)
    if v is None or not IDX[tk]: return None
    i = bisect.bisect_left(IDX[tk], t)
    if i == len(IDX[tk]): return None
    r = v[i]
    return r if (r[0] - t) <= tol else None

# ---------- load trades ----------
seen = set(); TR = []
for l in open(f"{D}/trades.jsonl"):
    t = json.loads(l)
    if t["id"] in seen: continue
    seen.add(t["id"])
    ts = pt(t["ct"])
    if ts is None or ts < T0 or t.get("blk"): continue
    TR.append((ts, t["tk"], t["side"] == "yes", float(t["yp"]), float(t["c"])))
TR.sort(key=lambda r: r[0])
ntot = len(TR)
print(f"trades: {ntot:,} usable (in-window, non-block, deduped)")

# ---------- rule predicates (POST-HOC selections from run 17 top repeating cells) ----------
def mbucket(m):
    if m < .10: return 0
    if m < .35: return 1
    if m < .65: return 2
    if m < .90: return 3
    return 4

RULES = {
    # run-17 dominant recurring ingredients: NO side + wings (<.10 / >.90 mid buckets)
    "NO_wings":  lambda yes, mb: (not yes) and mb in (0, 4),
    # the strongest cells concentrated here (>90 wing)
    "NO_gt90":   lambda yes, mb: (not yes) and mb == 4,
    # Study-2 lineage (YES-takers only), direct comparability with run 16
    "YES_only":  lambda yes, mb: yes,
    # known-toxic centre, kept as NEGATIVE CONTROL: sim losses here validate the machinery
    "NO_center": lambda yes, mb: (not yes) and mb == 2,
}

def fee_per_ct(p): return COST_A * p * (1.0 - p)

DAY = 86400
summary_rows = []

for rname, pred in RULES.items():
    t_rule = time.time()
    quals = []
    for ts, tk, is_yes, yp, c in TR:
        b0 = book_pre(tk, ts)
        if b0 is None: continue
        if not (0 < b0[1] < b0[2] < 1): continue           # two-sided books only (metric convention)
        if not pred(is_yes, mbucket((b0[1] + b0[2]) / 2)): continue
        quals.append((ts, tk, is_yes, yp, c))
    if not quals:
        print(f"\n-- RULE {rname}: no qualifying trades"); continue
    nev = {tk.rsplit("-", 1)[0] for _, tk, *_ in quals}
    ndisc = sum(1 for q in quals if q[0] < HOLD)
    print(f"\n-- RULE {rname}: qualified={len(quals):,}/{ntot:,} events={len(nev)} "
          f"DISC/HOLD {ndisc:,}/{len(quals)-ndisc:,} [{time.time()-t_rule:.0f}s]")
    for SHARE in SHARES:
        for CAP in CAPS:
            opens = []; cur_open = 0                      # heap: (release_ts, qty, tk, is_yes, price)
            missed = 0
            tot_gross_usd = 0.0; tot_fee_usd = 0.0; tot_minfee_usd = 0.0; tot_ct = 0.0
            util_samples = []
            day_pnl = collections.defaultdict(float)
            ev_cents = collections.defaultdict(float); ev_ct = collections.defaultdict(float)

            def realize(lot):
                """mark one released lot to its ts+H book; returns (pnl_usd, ct, exit_found)"""
                rt, q, etk, eyes, ep = lot
                ex = book_at_or_after(etk, rt)
                if ex is None:
                    return 0.0, q, False
                m = (ex[1] + ex[2]) / 2
                pct = (ep - m) * 100 if eyes else (m - ep) * 100   # cents/contract
                return pct * q / 100.0, q, True

            for ts, tk, is_yes, yp, c in quals:
                while opens and opens[0][0] <= ts:
                    pnl_usd, q, found = realize(heapq.heappop(opens))
                    tot_gross_usd += pnl_usd; tot_ct += q
                    cur_open -= q
                    d = dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%d")
                    day_pnl[d] += pnl_usd
                room = CAP - cur_open
                want = c * SHARE
                take = min(want, room)
                if take <= 0:
                    missed += 1; continue
                heapq.heappush(opens, (ts + H, take, tk, is_yes, yp))
                cur_open += take
                fee = fee_per_ct(yp) * take
                tot_fee_usd += fee
                tot_minfee_usd += max(fee, 0.01)
                util_samples.append(cur_open)

            while opens:                                   # drain tail lots past last trade
                rt_q = heapq.heappop(opens)
                pnl_usd, q, found = realize(rt_q)
                tot_gross_usd += pnl_usd; tot_ct += q; cur_open -= q
                d = dt.datetime.fromtimestamp(rt_q[0], dt.timezone.utc).strftime("%Y-%m-%d")
                day_pnl[d] += pnl_usd

            span_days = (quals[-1][0] - quals[0][0]) / DAY
            # Trade-level per-event arrays for the cluster bootstrap (same population selection as
            # the capped replay, but WITHOUT inventory-cap weighting -- documented convention).
            E = collections.defaultdict(lambda: [0.0, 0])
            for ts, tk, is_yes, yp, c in quals:
                ex = book_at_or_after(tk, ts + H)
                if ex is None: continue
                m = (ex[1] + ex[2]) / 2
                pct = (yp - m) * 100 if is_yes else (m - yp) * 100
                e = tk.rsplit("-", 1)[0]
                E[e][0] += pct * c; E[e][1] += c
            ev_s = np.array([v[0] for v in E.values()]); ev_n = np.array([v[1] for v in E.values()])
            k = len(ev_s)
            if k >= 3:
                ixs = rng.integers(0, k, (NB, k))
                bs = ev_s[ixs].sum(1) / ev_n[ixs].sum(1)
                lo, hi = np.percentile(bs, 2.5), np.percentile(bs, 97.5)
                mean_ctwt = float(ev_s.sum() / ev_n.sum())
            else:
                lo = hi = float("nan"); mean_ctwt = float(ev_s.sum() / ev_n.sum()) if k else float("nan")
            npass = len(day_pnl)
            util_avg = float(np.mean(util_samples)) if util_samples else 0.0
            util_max = int(max(util_samples)) if util_samples else 0
            summary_rows.append(dict(rule=rname, share=SHARE, cap=CAP,
                nq=len(quals), miss=missed, ct=tot_ct,
                gross=tot_gross_usd, net_lo=tot_gross_usd - tot_fee_usd,
                net_hi=tot_gross_usd - tot_minfee_usd,
                usd_day_gross=tot_gross_usd / span_days if span_days > 0 else float('nan'),
                usd_day_net=(tot_gross_usd - tot_minfee_usd) / span_days if span_days > 0 else float('nan'),
                pct_ctwt=mean_ctwt, ci_lo=lo, ci_hi=hi, events=k,
                util_avg=util_avg, util_max=util_max, days=npass))
            r = summary_rows[-1]
            print(f"   share={SHARE:.2f} cap={CAP:5d} | ct={tot_ct:8.0f} miss%={100*missed/max(1,len(quals)):4.1f}"
                  f" | gross=${tot_gross_usd:8.2f} net(${tot_gross_usd-tot_fee_usd:.2f}.."
                  f"${tot_gross_usd-tot_minfee_usd:.2f}) span={span_days:.1f}d"
                  f" | $/day(gross)=${r['usd_day_gross']:7.2f} $/day(net_hi)=${r['usd_day_net']:7.2f}")
            print(f"      uncapped trade-level mean={mean_ctwt:+.3f}c/ct 95%[{lo:+.3f},{hi:+.3f}]"
                  f" ev={k} util(avg/max)={util_avg:.0f}/{util_max}")

print("\n==== CONSOLIDATED SUMMARY (all post-hoc, nominal dollars, optimistic queue assumptions) ====")
print(f"{'rule':<10}{'share':>6}{'cap':>6}{'ct':>9}{'miss%':>7}{'net$lo':>10}{'net$hi':>10}"
      f"{'$/d gr':>9}{'$/d nh':>9}{'mean c':>8}{'ci':>18}{'ev':>4}")
for r in summary_rows:
    print(f"{r['rule']:<10}{r['share']:>6.2f}{r['cap']:>6d}{r['ct']:>9.0f}{100*r['miss']/max(1,r['nq']):>7.1f}"
          f"{r['net_lo']:>10.2f}{r['net_hi']:>10.2f}{r['usd_day_gross']:>9.2f}{r['usd_day_net']:>9.2f}"
          f"{r['pct_ctwt']:>+8.3f}[{r['ci_lo']:+.3f},{r['ci_hi']:+.3f}]{r['events']:>4}")

# ---------- EXP-D: multiple-testing reality check on run 17 cells ----------
print("\n==== EXP-D: Bonferroni reality check on run 17's 'repeating' cells (from cells.csv) ====")
rows = list(csv.DictReader(open(os.path.expanduser("~/kalshi/viz/data/cells.csv"))))
allc = [r for r in rows if r["repeats"] == "+" and r["order"] == "3"]
alpha = 0.05 / 1382                       # Bonferroni across the 1,382 tested cells
z_need = NormalDist().inv_cdf(1 - alpha / 2)
print(f"cells tested in run 17: 1,382; cells that 'repeat' maker+: "
      f"{sum(1 for r in rows if r['repeats']=='+')} (expected ~{0.05*1382:.0f} false repeats at naive 5%)")
print(f"Bonferroni alpha={alpha:.2e} -> need |z| >= {z_need:.2f} (per-cell z assumes event clustering "
      f"is captured by the pooled CI width)")
surv = []
for r in rows:
    try:
        m, lo, hi = float(r["mean"]), float(r["lo"]), float(r["hi"])
    except ValueError: continue
    se = (hi - lo) / (2 * 1.96)
    z = m / se if se > 0 else 0.0
    if abs(z) >= z_need:
        surv.append((z, r["factors"], r["cell"], r["n"], r["events"], m, lo, hi))
surv.sort(key=lambda t: -abs(t[0]))
print(f"cells surviving Bonferroni (|z| >= {z_need:.2f}): {len(surv)}")
for z, fac, cell, n, ev, m, lo, hi in surv[:15]:
    print(f"  z={z:5.2f} {m:+.2f}c [{lo:+.2f},{hi:+.2f}] n={n:>6} ev={ev:>3}  {fac}: {cell}")
print("(All still POST-HOC on spent data: candidates for a NEW preregistration, not evidence.)")
print(f"\nDone {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M UTC}. NOT EVIDENCE.")
