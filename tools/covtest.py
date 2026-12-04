import json,re,time,collections,datetime as dt
src=open("/home/bob/kalshi/tools/dashserv.py.new").read()
blk=src[src.index("GAP_S = 600.0"):src.index("cutoff=time.time()-36*3600")]
D="/home/bob/kalshi/data/lp1"; ACT=collections.deque(maxlen=24)
def log(m): print(m)
exec(blk)
_build_coverage()
out=coverage_out(time.time())
U=dt.timezone.utc
for g in out["gaps"]:
    print(dt.datetime.fromtimestamp(g["a"],U), "->", dt.datetime.fromtimestamp(g["b"],U), "%.1fh"%(g["dur_s"]/3600), "fills", g["exp_fills"], "ct", g["exp_ct"])
print({k:v for k,v in out.items() if k not in ("gaps","rate_fph")})
print("rate_fph", out["rate_fph"])
