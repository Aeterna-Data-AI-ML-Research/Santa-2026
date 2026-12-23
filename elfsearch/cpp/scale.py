"""Does a hot restart (which forgets its start) reach the public best? args: puzzles secs hi seeds rb"""
import sys
from run_vsa import *
from concurrent.futures import ThreadPoolExecutor
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'
best=rd(S+'best.csv'); ks=sys.argv[1].split(','); secs=float(sys.argv[2]); hi=float(sys.argv[3]); ns=int(sys.argv[4]); rb=float(sys.argv[5]); lo=float(sys.argv[6]) if len(sys.argv)>6 else .02
def f(a):
    k,s=a; o=launch(P[k],best[k],secs,s,hi,lo,rb,len(best[k])).stdout.read().strip().split('\n')[-1].split(); return k,int(o[o.index('min')+1]),int(o[o.index('end')+1]),int(o[o.index('ev')+1]),o[-1]
with ThreadPoolExecutor(2) as ex: r=list(ex.map(f,[(k,s) for k in ks for s in range(ns)]))
for k in ks: x=[q for q in r if q[0]==k]; print(k,'public',len(best[k]),'start-T',len(P[k].starts),len(P[k].targets),'min',sorted(q[1] for q in x),'end',sorted(q[2] for q in x),'ev/s %.0fk'%(sum(q[3] for q in x)/len(x)/secs/1000),x[0][4])
