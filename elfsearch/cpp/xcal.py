import sys,random,time
from concurrent.futures import ThreadPoolExecutor
sys.argv=['x','1','1','1','1','gap']+sys.argv[1:]
from recomb import *
secs=float(sys.argv[6]); arms=[tuple(map(float,a.split(':'))) for a in sys.argv[7].split(',')]
r=random.Random(3); T=[k for k in G if len(A[k][-1])-B[k]>=2 and len(A[k])>=4]; T=r.sample(T,8)
def one(j):
    a,k=j; hi,px,lo=a; v=A[k][-1]; pool=sorted({x for z in A[k] for x in z}-set(v)); o=launch_x(P[k],v,pool,secs,7,hi,lo,.05,B[k]+1,10,px,'vsx').stdout.read().split('\n'); e=[x for x in o if x[:1]=='E'][-1].split(); return a,k,int(e[e.index('min')+1])-B[k]
with ThreadPoolExecutor(2) as ex: R=list(ex.map(one,[(a,k) for a in arms for k in T]))
print('start gaps',[(k[-4:],len(A[k][-1])-B[k]) for k in T])
for a in arms: d=[x[2] for x in R if x[0]==a]; print('hi:px:lo',a,'above best',d,'mean %.2f'%(sum(d)/len(d)))
