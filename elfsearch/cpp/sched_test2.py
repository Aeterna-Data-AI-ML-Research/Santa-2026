import json,random,time,sys
from concurrent.futures import ProcessPoolExecutor
from run_vsa import *
A=json.load(open('/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/pool.json'))
def go(j):
    k,v=j; v=sorted(v); t=time.process_time(); q,pk=to_program(ValueSet(P[k],starts_of(P[k])+v),tries=200,seed=1,want_peak=True); return k,len(v),len(q) if q else -pk,time.process_time()-t
if __name__=='__main__':
    r=random.Random(5); J=[(k,A[k][0]) for k in r.sample([k for k in A if 150<=len(A[k][0])<=260],60)]
    with ProcessPoolExecutor(2) as ex: R=list(ex.map(go,J))
    for lo,hi in ((150,180),(180,200),(200,260)):
        x=[z for z in R if lo<=z[1]<hi]; print(lo,hi,'known-schedulable sets',len(x),'my scheduler ok',sum(z[2]==z[1] for z in x),'peaks when failed',sorted(-z[2] for z in x if z[2]<0),'cpu/try %.1f'%(sum(z[3] for z in x)/max(1,len(x))))
