# injected-effect check of the A5 P1 bootstrap math (same estimator as prereg_eval_v2.py A5)
import numpy as np
rng=np.random.default_rng(1)
for true_c in (+0.5, 0.0, -0.5):
    P=[];Q=[]
    for c in range(60):                       # 60 clusters, uneven sizes, noisy per-ct pnl
        n=rng.integers(5,200); q=rng.uniform(0.2,3,n); pnl=q*(true_c/100+rng.normal(0,0.03,n))
        P.append(pnl.sum()); Q.append(q.sum())
    P=np.array(P);Q=np.array(Q); idx=np.random.default_rng(20261205).integers(0,60,(3000,60))
    mb=100*P[idx].sum(1)/Q[idx].sum(1); lo,hi=np.percentile(mb,[2.5,97.5])
    print(f"true {true_c:+.2f}c/ct -> point {100*P.sum()/Q.sum():+.3f} CI [{lo:+.3f},{hi:+.3f}]")
