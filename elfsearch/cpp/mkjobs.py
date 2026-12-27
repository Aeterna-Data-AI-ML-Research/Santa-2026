"""mkjobs.py : jobs.json for hunt.py from the current gaps, start programs and recently shortened puzzles"""
import json
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; B=rd(S+'best.csv'); O=rd(S+'best_124111_ours.csv'); G={g[0]:g[1]-g[2] for g in json.load(open(S+'gaps.json')) if g[1]>g[2]}; L=json.load(open(S+'lineage.json'))
T=json.load(open(S+'starts_all.json')); ids={}; w={}; use=lambda k:min(1,sum(x[2] for x in T.get(k,[])))   # puzzles without a useful start get little time
GAP=dict(G); G={k:GAP.get(k,0) for k in T}
for k,g in G.items():
    n=len(B[k])
    if n<=280 and T.get(k) and (g or 75<=n<=280): ids[k]=max(150,round(600*(n/100)**2)); w[k]=((min(3,g) if n>75 else .4) if g else .03 if n>200 else .035 if n>=125 else .012)*(.4 if n<125 else .5 if n>=150 else 1)*(5 if k in ('scored_0016','scored_0079') else 1)*(.05+use(k))/ids[k]   # round 4 weights
J={'ids':ids,'w':w,'hi':[.3,.6],'lo':[.08],'rb':[.8],'age':[10],'tf':[1,1,1.5],'up':[[.3,2,10],[.3,2,10],[.6,2,10],[.6,2,10],[.1,0,1],[.3,2,30]],'jr':.8}; json.dump(J,open('jobs.tmp','w')); import os; os.replace('jobs.tmp','jobs.json'); T1=sum(w.values())
print(len(ids),'targets, mean CPU seconds',round(sum(ids[k]*w[k] for k in ids)/T1*1.5),'shortest',min(len(B[k]) for k in ids),'longest',max(len(B[k]) for k in ids))
