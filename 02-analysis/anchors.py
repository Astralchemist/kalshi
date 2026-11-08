import json, re, collections, statistics as st, datetime as dt, math, os
def parse(sub):
    if not sub: return None
    s=sub.replace("°","")
    m=re.match(r"\s*(-?\d+)\s*(?:to)\s*(-?\d+)",s)
    if m: return (int(m.group(1))+int(m.group(2)))/2
    m=re.match(r"\s*(-?\d+)\s*or above",s)
    if m: return int(m.group(1))+1.5
    m=re.match(r"\s*(-?\d+)\s*or below",s)
    if m: return int(m.group(1))-1.5
    return None
rows=[json.loads(l) for l in open("xsec.jsonl")]
snap=collections.defaultdict(lambda: collections.defaultdict(dict))
for r in rows:
    v=parse(r["sub"])
    if v is None: continue
    snap[round(r["ts"])][ (r["city"],r["ev"]) ][v] = (r["bb"]+r["ba"])/2
times=sorted(snap)
print(f"xsec snapshots: {len(times)} | span {(times[-1]-times[0])/60:.1f} min\n" if times else "no data\n")

def moments(d):
    tot=sum(d.values())
    if tot<=0: return None
    mean=sum(p*v for v,p in d.items())/tot
    var=sum(p*(v-mean)**2 for v,p in d.items())/tot
    return mean, math.sqrt(var), tot

print("="*80); print("ANCHOR 1: IMPLIED TEMPERATURE DISTRIBUTION (latest snapshot)"); print("="*80)
print(f"{'city / event':34} {'implied mean':>13} {'implied sd':>11} {'sum p':>7} {'coherence':>10}")
last=times[-1] if times else None
cur={}
if last:
    for (city,ev),d in sorted(snap[last].items()):
        m=moments(d)
        if not m: continue
        mean,sd,tot=m; cur[(city,ev)]=(mean,sd,tot)
        flag = "OK" if 0.95<=tot<=1.06 else ("ARB?" if tot<0.95 else "wide")
        print(f"{(city+' '+str(ev)[-8:])[:34]:34} {mean:12.2f}F {sd:10.2f}F {tot:7.3f} {flag:>10}")

print("\n"+"="*80); print("ANCHOR 2: TREND — drift of implied mean & collapse of sd"); print("="*80)
if len(times)>=3:
    print(f"{'city / event':34} {'Δmean/hr':>10} {'Δsd/hr':>9} {'direction':>12} {'state':>14}")
    for key in cur:
        ser=[(t,moments(snap[t][key])) for t in times if key in snap[t]]
        ser=[(t,m) for t,m in ser if m]
        if len(ser)<3: continue
        dtm=(ser[-1][0]-ser[0][0])/3600
        if dtm<=0: continue
        dmean=(ser[-1][1][0]-ser[0][1][0])/dtm
        dsd=(ser[-1][1][1]-ser[0][1][1])/dtm
        direc = "warming" if dmean>0.05 else "cooling" if dmean<-0.05 else "flat"
        state = "RESOLVING" if dsd<-0.05 else "widening" if dsd>0.05 else "stable"
        print(f"{(key[0]+' '+str(key[1])[-8:])[:34]:34} {dmean:+9.2f}F {dsd:+8.2f}F {direc:>12} {state:>14}")
else: print("  (need >=3 snapshots; recorder just started)")

print("\n"+"="*80); print("COOLDOWN: order-flow imbalance by hour (inventory-event risk)"); print("="*80)
if os.path.exists("trades.jsonl"):
    def pt(s):
        s=s.replace('Z','')
        for f in ('%Y-%m-%dT%H:%M:%S.%f','%Y-%m-%dT%H:%M:%S'):
            try: return dt.datetime.strptime(s,f).replace(tzinfo=dt.timezone.utc)
            except ValueError: pass
    tr=[json.loads(l) for l in open("trades.jsonl")]
    h=collections.defaultdict(lambda:[0.0,0.0,0])
    for t in tr:
        d=pt(t["ct"])
        if not d: continue
        b=h[d.hour]
        if t["side"]=="yes": b[0]+=t["c"]
        else: b[1]+=t["c"]
        b[2]+=1
    print(f"{'hour UTC':>9} {'yes c':>9} {'no c':>9} {'imbalance':>11} {'trades':>7} {'flag':>12}")
    for hr in sorted(h):
        y,n,c=h[hr]; tot=y+n
        if tot<=0: continue
        imb=(y-n)/tot
        flag="COOLDOWN" if abs(imb)>0.60 and c>=20 else ("watch" if abs(imb)>0.40 and c>=20 else "")
        print(f"{hr:8d}h {y:9.0f} {n:9.0f} {imb:+10.2f} {c:7d} {flag:>12}")
    print("\n  imbalance = (yes-no)/total taker contracts. |imb|>0.60 means flow is")
    print("  overwhelmingly one-sided -> a maker accumulates inventory fast. pull quotes.")
else: print("  (no trades.jsonl)")
