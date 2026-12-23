"""prodv.py WORKERS SECS KEY=V.. : where shortenings come from, by chain length k and target size, and by search method"""
import sys,json,collections
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; B=rd(S+'best.csv'); A=json.load(open(S+'starts_all.json')); W=int(sys.argv[1]); secs=float(sys.argv[2]); env=dict(x.split('=') for x in sys.argv[3:]); ids=['scored_'+x for x in '0174 0105 0609 0038 0756 0193 0629 0336 0426 0497'.split()]
def go(k): return launch_x(P[k],A[k][0][3],[],secs,5,.2,.1,.8,len(B[k]),10,0,'vsi',{'VSA_NM':'600','VSA_UP':'.1','VSA_PW':'0','VSA_MS':'50',**env}).stdout.read().split('\n')
K=collections.defaultdict(lambda:[0]*4); G=collections.defaultdict(lambda:[0]*4)
with ThreadPoolExecutor(W) as ex:
    for o in ex.map(go,ids):
        for l in o:
            f=l.split()
            if f and f[0]=='IK': K[int(f[1]),int(f[2])]=[a+b for a,b in zip(K[int(f[1]),int(f[2])],[int(f[3]),int(f[4]),int(f[5]),float(f[6])])]
            if f and f[0]=='IG': G[int(f[1])]=[a+b for a,b in zip(G[int(f[1])],[int(f[2]),int(f[3]),int(f[4]),float(f[5])])]
T=sum(v[3] for v in K.values()); print('rebuild seconds %.0f'%T); print('chain k | bits: share of time %, shortenings per 100 s')
for k in range(1,9):
    print(k,' '.join('%d-%d: %.1f%% %.1f |'%(b*4,b*4+3,100*K[k,b][3]/T,100*K[k,b][1]/K[k,b][3]) for b in range(16) if K[k,b][3]>.004*T),'| all: calls %d shorter %d equal %d time %.0f%%'%(*[sum(K[k,b][i] for b in range(16)) for i in range(3)],100*sum(K[k,b][3] for b in range(16))/T))
for g,n in enumerate(['one new value','pair scan','two steps','near miss','remainder','other']): v=G[g]; print('%-14s plans %7d shorter %5d equal %6d time %3.0f%% shortenings per 100 s %.1f'%(n,v[0],v[1],v[2],100*v[3]/T,100*v[1]/max(v[3],1e-9)))
