import urllib.request, json, time, sys, datetime as dt
UA={"User-Agent":"Mozilla/5.0"}; B="https://api.elections.kalshi.com/trade-api/v2"
CITIES=("KXHIGHTATL","KXHIGHMIA","KXHIGHNY","KXHIGHLAX","KXHIGHTDAL","KXHIGHCHI")
def get(u,tries=3):
    for i in range(tries):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=20))
        except Exception:
            if i==tries-1: raise
            time.sleep(1.5*(i+1))
DUR=int(sys.argv[1]) if len(sys.argv)>1 else 86400
INT=float(sys.argv[2]) if len(sys.argv)>2 else 30.0
import os
if os.path.exists(".xsec.deadline"): END=float(open(".xsec.deadline").read())
else: END=time.time()+DUR; open(".xsec.deadline","w").write(str(END))
f=open("xsec.jsonl","a"); t0=time.time(); n=0; err=0; cyc=0
print(f"[{dt.datetime.now():%H:%M:%S}] xsec start cities={len(CITIES)} int={INT}s",flush=True)
while time.time() < END:
    cyc+=1; ts=time.time()
    for c in CITIES:
        try:
            for m in get(f"{B}/markets?series_ticker={c}&status=open&limit=80")["markets"]:
                try:
                    yb=1-float(m["no_ask_dollars"]); ya=1-float(m["no_bid_dollars"])
                except Exception: continue
                if ya<=yb: continue
                f.write(json.dumps({"ts":ts,"city":c,"tk":m["ticker"],
                    "ev":m.get("event_ticker"),"fs":m.get("floor_strike"),
                    "cap":m.get("cap_strike"),"sub":m.get("yes_sub_title") or m.get("no_sub_title"),
                    "bb":yb,"ba":ya,"oi":float(m.get("open_interest_fp") or 0),
                    "v24":float(m.get("volume_24h_fp") or 0)})+"\n"); n+=1
        except Exception: err+=1
    f.flush()
    if cyc%60==0: print(f"[{dt.datetime.now():%H:%M:%S}] cyc={cyc} rows={n} err={err}",flush=True)
    time.sleep(INT)
print(f"DONE rows={n} err={err}",flush=True)
