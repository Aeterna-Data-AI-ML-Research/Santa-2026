import json,sys,statistics as st
from run_vsa import *
A=json.load(open('/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/pool.json')); n=int(sys.argv[1]); R={}
for r in range(n):
    for k in ('scored_0609','scored_0508'):
        qs=[(b,launch_x(P[k],A[k][0],[],4,r+1,1.2,.3,.1,len(A[k][0]),10,0,b)) for b in (sys.argv[2:] if r%2 else sys.argv[:1:-1])]
        for b,q in qs: e=[x for x in q.stdout.read().split('\n') if x[:1]=='E'][-1].split(); R.setdefault((k,b),[]).append(int(e[e.index('ev')+1])/4000)
for q,x in sorted(R.items()): print(q,'k events/s median %.0f max %.0f'%(st.median(x),max(x)))
