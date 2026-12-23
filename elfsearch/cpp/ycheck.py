import json
from run_vsa import *
A=json.load(open('/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/pool.json')); ps=[]
for k in ('scored_0508','scored_0609'):
    v=A[k]; pool=sorted({x for z in v[1:] for x in z}-set(v[0])); q=launch_x(P[k],v[0],pool,8,1,.8,.2,.25,len(v[0]),10,.3,'vsy',{'VSA_INC':'1'}); ps.append((k,len(pool),q))
for k,n,q in ps: print(k,'pool',n,[l[:260] for l in q.stdout.read().split('\n') if l[:1] in 'TEIVD'])
