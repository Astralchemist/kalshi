import urllib.request, json, time, sys, datetime as dt
from concurrent.futures import ThreadPoolExecutor
UA={"User-Agent":"Mozilla/5.0"}
B="https://api.elections.kalshi.com/trade-api/v2"
SERIES=("KXHIGHTATL","KXHIGHMIA","KXHIGHNY","KXHIGHLAX","KXHIGHTDAL","KXHIGHTBOS","KXHIGHAUS","KXHIGHCHI")
DUR=int(sys.argv[1]) if len(sys.argv)>1 else 86400
BOOK_INT=float(sys.argv[2]) if len(sys.argv)>2 else 1.0
NMKT=int(sys.argv[3]) if len(sys.argv)>3 else 10
WORKERS=int(sys.argv[4]) if len(sys.argv)>4 else 5
REFRESH=1800; TRADE_EVERY=8

def get(u,tries=3):
    for i in range(tries):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=20))
        except Exception:
            if i==tries-1: raise
            time.sleep(1.0*(i+1))

def pick(n):
    out=[]
    for s in SERIES:
        try: ms=get(f"{B}/markets?series_ticker={s}&status=open&limit=80")["markets"]
        except Exception: continue
        for m in ms:
            try:
                yb=1-float(m["no_ask_dollars"]); ya=1-float(m["no_bid_dollars"])
                v=float(m.get("volume_24h_fp") or 0)
            except Exception: continue
            if ya>yb and v>0: out.append((v,m["ticker"],(yb+ya)/2))
    out.sort(reverse=True)
    sel=[]; seen=set()
    for r in out[:max(n-3,1)]+[x for x in sorted(out,key=lambda r:abs(r[2]-0.5))][:3]:
        if r[1] not in seen: seen.add(r[1]); sel.append(r[1])
    return sel[:n]

def fetch_book(tk):
    d=get(f"{B}/markets/{tk}/orderbook").get("orderbook_fp") or {}
    yes=[(float(p),float(s)) for p,s in (d.get("yes_dollars") or [])]
    no =[(float(p),float(s)) for p,s in (d.get("no_dollars")  or [])]
    bb=max([p for p,_ in yes],default=0.0); ba=1-max([p for p,_ in no],default=1.0)
    return {"ts":time.time(),"tk":tk,"bb":bb,"ba":ba,
            "bsz":sum(s for p,s in yes if p==bb),
            "asz":sum(s for p,s in no if abs(p-(1-ba))<1e-9),
            "dy":sum(s for _,s in yes),"dn":sum(s for _,s in no),"r":3}

import os
def deadline(name):
    # persisted so a restart resumes the original window instead of starting a fresh one
    f=f".{name}.deadline"
    if os.path.exists(f): return float(open(f).read())
    d=time.time()+DUR; open(f,"w").write(str(d)); return d
END=deadline("rec3")
seen_tr=set()
if os.path.exists("trades.jsonl"):
    for l in open("trades.jsonl"):
        try: seen_tr.add(json.loads(l)["id"])
        except Exception: pass
bf=open("books.jsonl","a"); tf=open("trades.jsonl","a")
sel=pick(NMKT); last_ref=time.time(); cyc=0; nb=nt=err=0; t0=time.time()
def log(m): print(f"[{dt.datetime.now():%H:%M:%S}] {m}",flush=True)
log(f"rec3 THREADED start workers={WORKERS} int={BOOK_INT}s markets={len(sel)} resumed_trades={len(seen_tr)} remaining={(END-time.time())/3600:.2f}h")
ex=ThreadPoolExecutor(max_workers=WORKERS)
while time.time() < END:
    cyc+=1; c0=time.time()
    if time.time()-last_ref>REFRESH:
        try:
            new=pick(NMKT)
            if new: sel=new; log(f"refreshed -> {len(sel)} markets")
        except Exception: pass
        last_ref=time.time()
    for r in ex.map(lambda tk: (lambda: fetch_book(tk))(), sel):
        try: bf.write(json.dumps(r)+"\n"); nb+=1
        except Exception: err+=1
    if cyc%TRADE_EVERY==0:
        def ft(tk):
            try: return get(f"{B}/markets/trades?ticker={tk}&limit=100").get("trades",[])
            except Exception: return []
        for lst in ex.map(ft,sel):
            for t in lst:
                if t["trade_id"] in seen_tr: continue
                seen_tr.add(t["trade_id"])
                tf.write(json.dumps({"tk":t["ticker"],"id":t["trade_id"],"ct":t["created_time"],
                    "c":float(t["count_fp"]),"yp":float(t["yes_price_dollars"]),
                    "side":t["taker_side"],"bs":t.get("taker_book_side"),
                    "blk":t.get("is_block_trade")})+"\n"); nt+=1
    bf.flush(); tf.flush()
    if cyc%200==0: log(f"cyc={cyc} books={nb} trades={nt} err={err} cycle={time.time()-c0:.2f}s elapsed={(time.time()-t0)/3600:.2f}h")
    time.sleep(max(0.0,BOOK_INT-(time.time()-c0)))
log(f"DONE books={nb} trades={nt} err={err}")
