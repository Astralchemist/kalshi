# EXPLORATORY, NOT EVIDENCE: polynomial-expansion pass over data/s4-maker-switch (Study 4 was scored on 2026-11-27; discovery lane).
# Question: do degree-2/3 feature expansions rank maker P&L 300s better out-of-time than a linear main-effects model?
# Leakage control: features = last book strictly BEFORE the trade (30s tolerance); target = mid at +300s (30s tol).
# Validation: leave-one-day-out over the 7 capture days; alpha tuned only on the 6 training days via grouped inner CV.
# Selection metrics are ranked WITHIN each held-out day (top/bottom decile, top/bottom 1%).
#   python3 analysis/poly_expand_explore.py ~/kalshi/data/s4-maker-switch
import collections, datetime as dt, json, sys
import numpy as np, pandas as pd
from scipy import sparse, stats
from sklearn.linear_model import Ridge
from sklearn.metrics import roc_auc_score, r2_score, mean_absolute_error
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import OneHotEncoder, PolynomialFeatures, StandardScaler

D = sys.argv[1] if len(sys.argv) > 1 else "data/s4-maker-switch"
FEAT = f"{D}/_poly_trades.csv"
ALPHAS = [3, 10, 30, 100, 300, 1000]
NB = 4000
rng = np.random.default_rng(20261127)
df = pd.read_csv(FEAT)
df["mom"] = df["mom"].fillna(0).clip(-5, 5)
df["logc"] = np.log1p(df["c"]); df["logburst"] = np.log1p(df["burst"])
df["mid_dev"] = (df["mid"] - .5) * 2
df["spread"] = df["spread_c"].clip(upper=8)
tod = df["ts"] % 86400 / 86400 * 2 * np.pi
df["tod_sin"] = np.sin(tod); df["tod_cos"] = np.cos(tod)
NUM = ["mid_dev","spread","logc","mom","mom_missing","imb_t","logburst","lead","tod_sin","tod_cos"]
CAT = ["side","city","hband","midband","spreadband","sizeband","leadband","imbband","momband","burstband"]
y_raw = df["pnl"].values
day = df["day"].values
EV = df["ev"].values
N = len(df)

def encodings(tr):
    sc = StandardScaler().fit(df.loc[tr, NUM])
    Xn = sc.transform(df[NUM])
    oh = OneHotEncoder(drop="first", sparse_output=True, handle_unknown="ignore").fit(df.loc[tr, CAT])
    Xc = oh.transform(df[CAT])
    base = sparse.hstack([sparse.csr_matrix(Xn), Xc]).tocsr()
    names = NUM + list(oh.get_feature_names_out(CAT))
    return base, names

def build(name, base):
    if name == "main":
        return base, None
    deg = 2 if name.startswith("poly2") else 3
    cols = slice(None) if name.endswith("_all") else slice(0, len(NUM))
    P = PolynomialFeatures(deg, include_bias=False).fit_transform(base[:, cols])
    P = StandardScaler(with_mean=False).fit_transform(P)
    return P, cols

def spearman(p, y):
    if len(y) < 50 or np.std(p) == 0: return 0.0
    return stats.spearmanr(p, y).statistic

def fit_alpha(X, tr, inner_days, name):
    """pick alpha by mean Spearman across grouped inner folds on training days only"""
    best = (None, -9)
    for a in ALPHAS:
        ss = []
        for itr, iva in GroupKFold(n_splits=min(3, len(inner_days))).split(np.zeros(tr.sum()), groups=day[tr]):
            it = np.where(tr)[0][itr]; iv = np.where(tr)[0][iva]
            yt = np.clip(y_raw[it], *np.quantile(y_raw[it], [.01, .99]))
            m = Ridge(alpha=a, solver="lsqr").fit(X[it], yt)
            ss.append(spearman(m.predict(X[iv]), y_raw[iv]))
        sc = np.mean(ss) if ss else -9
        if sc > best[1]: best = (a, sc)
    return best[0], best[1]

def select_sets(p, m):
    """within-day top/bottom decile and 1% flags on held-out rows"""
    top = np.zeros(N, bool); bot = np.zeros(N, bool); top1 = np.zeros(N, bool); bot1 = np.zeros(N, bool)
    for d in np.unique(day[m]):
        ix = np.where(m & (day == d))[0]
        r = stats.rankdata(p[ix], method="ordinal") / len(ix)
        top[ix[r > .9]] = True; bot[ix[r <= .1]] = True
        top1[ix[r > .99]] = True; bot1[ix[r <= .01]] = True
    return top, bot, top1, bot1

def clus_mean(mask):
    g = collections.defaultdict(lambda: [0., 0])
    for i in np.where(mask)[0]: g[EV[i]][0] += y_raw[i]; g[EV[i]][1] += 1
    s = np.array([v[0] for v in g.values()]); n = np.array([v[1] for v in g.values()])
    if len(s) < 3: return float("nan"), float("nan"), float("nan")
    idx = rng.integers(0, len(s), (NB, len(s)))
    bs = s[idx].sum(1) / n[idx].sum(1)
    return s.sum() / n.sum(), np.percentile(bs, 2.5), np.percentile(bs, 97.5)

def clus_diff(ma, mb):
    evs = np.array(sorted(set(EV[ma]) | set(EV[mb]))); pos = {e: i for i, e in enumerate(evs)}
    def agg(mask):
        s = np.zeros(len(evs)); n = np.zeros(len(evs))
        for i in np.where(mask)[0]: s[pos[EV[i]]] += y_raw[i]; n[pos[EV[i]]] += 1
        return s, n
    sa, na = agg(ma); sb, nb = agg(mb)
    idx = rng.integers(0, len(evs), (NB, len(evs)))
    with np.errstate(invalid="ignore", divide="ignore"):
        d = sa[idx].sum(1) / na[idx].sum(1) - sb[idx].sum(1) / nb[idx].sum(1)
    d = d[np.isfinite(d)]
    return sa.sum() / na.sum() - sb.sum() / nb.sum(), np.percentile(d, 2.5), np.percentile(d, 97.5)

print(f"=== EXPLORATORY polynomial expansion | data={D} | {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M UTC}")
print(f"NOT EVIDENCE (post-scoring discovery on spent data/s4-maker-switch). target=maker P&L 300s c/contract; ranked within held-out day.")
print(f"n={N:,} trades, {len(set(EV))} events, {len(set(day))} days\n")

results = {}; preds = {}; metas = {}
for name in ["main", "poly2_cont", "poly2_all", "poly3_all"]:
    base, names = encodings(np.ones(N, bool))
    X, cols = build(name, base)
    p = np.full(N, np.nan); chosen = []
    for d in range(7):
        te = day == d; tr = ~te
        if name == "poly3_all":
            a, _ = fit_alpha(X, tr, range(7), name) if d == 0 else (chosen[0], None)
        else:
            a, _ = fit_alpha(X, tr, [x for x in range(7) if x != d], name)
        chosen.append(a)
        yt = np.clip(y_raw[tr], *np.quantile(y_raw[tr], [.01, .99]))
        m = Ridge(alpha=a, solver="lsqr").fit(X[tr], yt)
        p[te] = m.predict(X[te])
    preds[name] = p; metas[name] = (X, names, cols, chosen[0])
    m = ~np.isnan(p)
    top, bot, top1, bot1 = select_sets(p, m)
    results[name] = dict(
        r2=r2_score(y_raw[m], p[m]), mae=mean_absolute_error(y_raw[m], p[m]),
        rho=spearman(p[m], y_raw[m]),
        auc=roc_auc_score(y_raw[m] > 0, p[m]), acc=np.mean((p[m] > 0) == (y_raw[m] > 0)),
        allm=clus_mean(m), top_ci=clus_mean(top), bot_ci=clus_mean(bot),
        top1_ci=clus_mean(top1), bot1_ci=clus_mean(bot1), alpha=chosen[0],
        top=top, bot=bot, top1=top1)

print(f"{'model':12} {'alpha':>5} {'R2':>8} {'MAE':>6} {'rho':>7} {'AUC':>6} {'sign':>6} | "
      f"{'all':>16} {'top10%':>20} {'bot10%':>20} {'top1%':>16} {'bot1%':>16}")
for name, r in results.items():
    def f(t): return f"{t[0]:+.2f}[{t[1]:+.2f},{t[2]:+.2f}]"
    print(f"{name:12} {r['alpha']:>5} {r['r2']:>8.4f} {r['mae']:>6.3f} {r['rho']:>7.4f} {r['auc']:>6.4f} "
          f"{r['acc']:>6.3f} | {f(r['allm']):>16} {f(r['top_ci']):>20} {f(r['bot_ci']):>20} {f(r['top1_ci']):>16} {f(r['bot1_ci']):>16}")

print("\n--- per-day top-decile mean (c/contract), selected within day")
for name in results:
    row = []
    for d in range(7):
        mk = results[name]["top"] & (day == d)
        row.append(f"d{d}:{y_raw[mk].mean():+.2f}(n{mk.sum()})")
    print(f"  {name:12} " + " ".join(row))

print("\n--- poly2_all minus main, paired event-cluster bootstrap (top decile / top 1%)")
for lab, key in (("top10%", "top"), ("top1%", "top1")):
    a, lo, hi = clus_diff(results["poly2_all"][key], results["main"][key])
    print(f"  {lab}: {a:+.3f}c  cluster95=[{lo:+.3f},{hi:+.3f}]")

# coefficient stability: fit odd vs even days, compare standardized coefficients among top full-fit terms
X, names, cols, a = metas["poly2_all"]
coefs = {}
for lab, days in (("odd", [1,3,5]), ("even", [0,2,4,6])):
    tr = np.isin(day, days)
    yt = np.clip(y_raw[tr], *np.quantile(y_raw[tr], [.01, .99]))
    coefs[lab] = Ridge(alpha=max(a, 100), solver="lsqr").fit(X[tr], yt).coef_
allm = Ridge(alpha=max(a, 100), solver="lsqr").fit(X, np.clip(y_raw, *np.quantile(y_raw, [.01, .99]))).coef_
order = np.argsort(-np.abs(allm))[:60]
same = np.sign(coefs["odd"]) == np.sign(coefs["even"])
keep = [i for i in order if same[i] and min(abs(coefs["odd"][i]), abs(coefs["even"][i])) > 0][:25]
print("\n--- largest stable degree-2 terms (fit direction same on odd/even days; descriptive, not a test)")
for i in keep:
    print(f"  odd {coefs['odd'][i]:+.3f} even {coefs['even'][i]:+.3f} full {allm[i]:+.3f}  {names[i]}")
print(f"\ncoef correlation odd-vs-even over all {len(allm)} terms: "
      f"{np.corrcoef(coefs['odd'], coefs['even'])[0,1]:.3f}")

np.savez_compressed(f"{D}/_poly_preds.npz", **{k: v for k, v in preds.items()})
print(f"\nsaved per-trade OOS predictions -> {D}/_poly_preds.npz")
