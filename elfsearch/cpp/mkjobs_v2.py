"""mkjobs.py : jobs.json for hunt.py from the current gaps, start programs and recently shortened puzzles"""
import json
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; B=rd(S+'best.csv'); O=rd(S+'best_124111_ours.csv'); G={g[0]:g[1]-g[2] for g in json.load(open(S+'gaps.json')) if g[1]>g[2]}; L=json.load(open(S+'lineage.json'))
T=json.load(open(S+'starts.json')); ids={}; w={}
for k,g in G.items():
    n=len(B[k])
    if n<=200 and T.get(k): ids[k]=max(150,round(600*(n/100)**2)); w[k]=(min(3,g) if n>75 else .4)/ids[k]
J={'ids':ids,'w':w,'hi':[.3,.6],'lo':[.08],'rb':[.8],'age':[10],'tf':[1,2],'up':[[.3,2,1],[.3,2,3],[.15,1,3],[.1,0,1],[.4,2,2]]}; json.dump(J,open('jobs.tmp','w')); import os; os.replace('jobs.tmp','jobs.json'); T1=sum(w.values())
print(len(ids),'targets, mean CPU seconds',round(sum(ids[k]*w[k] for k in ids)/T1*1.5),'shortest',min(len(B[k]) for k in ids),'longest',max(len(B[k]) for k in ids))
