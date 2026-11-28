# BOOTSTRAP SELF-TEST for prereg_eval_lp.py:110-123 (the P1 load-bearing CI).
# Feeds the EXACT bootstrap code synthetic cluster data with a KNOWN mean and checks:
#   (a) does the CI cover the true mean?  (calibration)
#   (b) is the CI the RIGHT SCALE? (a per-fill ¢/ct CI should be ~ cents, not dollars)
#   (c) does it match a textbook cluster-bootstrap of the per-fill mean?
# Read-only; does not touch the frozen eval file.
import numpy as np, collections

NB = 3000
rng_master = np.random.default_rng(7)

def eval_bootstrap(cl, tier_keys, seed=20261127):
    """EXACT copy of prereg_eval_lp.py:110-123 logic for one tier."""
    rng = np.random.default_rng(seed)
    keys = [k for k in cl if k in tier_keys]
    S = np.array([sum(cl[k]) for k in keys])
    if len(S) < 5:
        return (float('nan'),)*3
    idx = rng.integers(0, len(S), (NB, len(S)))
    bs = (S[idx].sum(1)/max(S.sum(),1e-9))*sum(s>0 or True for s in S)*(np.array([len(cl[k]) for k in keys])[idx].sum(1))
    n_i = np.array([len(cl[k]) for k in keys]); e_i = S/n_i
    be = e_i[idx].mean(1); bs = be*S.sum()/max(e_i.sum(),1e-9) if e_i.sum()!=0 else be
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return (float(np.mean(bs)), float(lo), float(hi))

def textbook_cluster_bootstrap_mean_per_fill(cl, tier_keys, seed=20261127, NB=3000):
    """Correct cluster bootstrap of the OVERALL per-fill mean pnl (the quantity P1 cares about: ¢/ct)."""
    rng = np.random.default_rng(seed)
    keys = [k for k in cl if k in tier_keys]
    # overall per-fill mean = total pnl / total fills
    allp = [p for k in keys for p in cl[k]]
    true_mean = np.mean(allp)
    # resample CLUSTERS with replacement, recompute overall per-fill mean each time
    boots = []
    for _ in range(NB):
        idx = rng.integers(0, len(keys), len(keys))
        samp = [p for i in idx for p in cl[keys[i]]]
        boots.append(np.mean(samp))
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return true_mean, float(np.mean(boots)), lo, hi

print("=== TEST 1: known positive per-fill mean +0.5c (=$0.005/fill), 40 clusters x 50 fills ===")
# Build clusters: each fill pnl ~ N(0.005, 0.02) dollars. True per-fill mean = 0.005 $ = 0.5c
cl = {}
true_per_fill = 0.005
for c in range(40):
    key = f"T2500|EV{c}|0"
    cl[key] = list(rng_master.normal(true_per_fill, 0.02, 50))
keys = set(cl)
mu, lo, hi = eval_bootstrap(cl, keys)
tm, bmean, tlo, thi = textbook_cluster_bootstrap_mean_per_fill(cl, keys)
allp = [p for k in cl.values() for p in k]
actual_mean = np.mean(allp)
print(f"  actual per-fill mean (data):   ${actual_mean:.5f}  ({actual_mean*100:.3f}c/ct)")
print(f"  EVAL bootstrap:  mean=${mu:.5f}  CI95=[${lo:.5f}, ${hi:.5f}]  ({lo*100:.3f}c .. {hi*100:.3f}c)")
print(f"  TEXTBOOK bootstrap: mean=${bmean:.5f} CI95=[${tlo:.5f}, ${thi:.5f}]  ({tlo*100:.3f}c .. {thi*100:.3f}c)")
print(f"  -> EVAL CI covers true mean? {lo <= actual_mean <= hi}")
print(f"  -> EVAL CI width: ${hi-lo:.5f}   TEXTBOOK width: ${thi-tlo:.5f}   ratio EVAL/TEXTBOOK = {(hi-lo)/(thi-tlo):.2f}x")
print(f"  -> P1 gate (lo > +0.35c = $0.0035): EVAL says {'PASS' if lo > 0.0035 else 'FAIL'}, TEXTBOOK says {'PASS' if tlo > 0.0035 else 'FAIL'}")

print("\n=== TEST 2: known NEGATIVE per-fill mean -0.5c (should FAIL P1) ===")
cl2 = {}
for c in range(40):
    key = f"T2500|EV{c}|0"
    cl2[key] = list(rng_master.normal(-0.005, 0.02, 50))
keys2 = set(cl2)
mu2, lo2, hi2 = eval_bootstrap(cl2, keys2)
tm2, bmean2, tlo2, thi2 = textbook_cluster_bootstrap_mean_per_fill(cl2, keys2)
allp2 = [p for k in cl2.values() for p in k]
am2 = np.mean(allp2)
print(f"  actual per-fill mean: ${am2:.5f} ({am2*100:.3f}c/ct)")
print(f"  EVAL:   CI95=[${lo2:.5f},${hi2:.5f}] ({lo2*100:.3f}c..{hi2*100:.3f}c)  P1: {'PASS' if lo2>0.0035 else 'FAIL'}")
print(f"  TEXTBOOK: CI95=[${tlo2:.5f},${thi2:.5f}] ({tlo2*100:.3f}c..{thi2*100:.3f}c)  P1: {'PASS' if tlo2>0.0035 else 'FAIL'}")

print("\n=== TEST 3: the SCALE question — what quantity is the EVAL CI actually measuring? ===")
# If EVAL CI is in DOLLARS (total) not ¢/ct, then 'lo > 0.35' compares dollars to cents -> bug.
# Inspect: with 40 clusters x 50 fills x ~$0.005, total $ ~ 40*50*0.005 = $10.
# If EVAL 'lo' is ~$-x..$+x around $10, it's a TOTAL not a per-fill mean.
print(f"  EVAL 'mean' from TEST1 = ${mu:.4f}. Total pnl in that dataset = ${sum(sum(v) for v in cl.values()):.4f}")
print(f"  If EVAL mean ~= total pnl -> it's measuring TOTAL $, and 'lo>0.35' is comparing $ to c (BUG).")
print(f"  If EVAL mean ~= ${actual_mean:.5f} (per-fill) -> it's correctly scaled.")
