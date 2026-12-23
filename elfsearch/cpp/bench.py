import json,random,time,sys
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
best=rd(S+'live/best.csv'); old=rd(S+'p22/ds_goodpjw2008__santa-2026-dag-lns-programs/frontier_22nov.csv')
gap=[g for g in json.load(open(S+'live/gaps.json')) if 95<=g[1]<=175]; random.seed(3); ids=[g[0] for g in random.sample(gap,4)]
cfgs=[(1,0.01,0.3),(3,0.02,0.3)]
qs=[(k,c,launch(P[k],old[k],float(sys.argv[1]),1,*c,len(old[k]))) for k in ids for c in cfgs]
for k,c,q in qs:
    o=q.communicate()[0].strip().split('\n'); V=[l for l in o if l.startswith('V')]; m=None
    if V:
        a=V[-1].split(); t=time.time(); pr=to_prog(P[k],list(map(int,a[3:])),20); m=(len(pr) if pr else None, bool(pr) and is_valid(P[k],pr), round(time.time()-t,1))
    print(k,c,'old',len(old[k]),'pub',len(best[k]),'sched',m,'|',o[-1])
