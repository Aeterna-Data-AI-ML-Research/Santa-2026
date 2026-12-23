import json
from run_vsa import *
A=json.load(open('/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/pool.json')); q=[]
for k in ('scored_0508','scored_0609','scored_0672'):
    for nm in ('0','150'): q.append((k,nm,launch_x(P[k],A[k][0],[],10,1,.8,.3,.5,len(A[k][0]),10,0,'vsn',{'VSA_INC':'1','VSA_NM':nm})))
for k,nm,x in q: print(k,nm,[l[-190:] for l in x.stdout.read().split('\n') if l[:1] in ('T','E')])
