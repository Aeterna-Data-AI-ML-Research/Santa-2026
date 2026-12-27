"""corr.py WORKERS SECS SEEDS ids : does the length midway predict the end, within one puzzle? Repeated coolings from molten sets; prints the within-puzzle correlation at every trace point"""
import sys,json,statistics as st
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; B=rd(S+'best.csv'); A=json.load(open(S+'starts_all.json'))
W,T,N=int(sys.argv[1]),float(sys.argv[2]),int(sys.argv[3]); ids=['scored_'+x for x in sys.argv[4].split(',')]
BASE={'VSA_NM':'600','VSA_STAGE':'1','VSA_UP':'.6','VSA_PW':'2','VSA_RL':'0','VSA_TR':'1'}; M={}
def melt(j):
    k,q=j; o=launch_x(P[k],A[k][0][3],[],30,70+q,6,6,.8,len(B[k]),10,0,'vsr',{**BASE,'VSA_FLAT':'1'}).stdout.read().split('\n'); M[j]=list(map(int,[l.split() for l in o if l[:2]=='S '][-1][3:]))
def go(j):
    k,q=j; n=len(B[k]); o=launch_x(P[k],M[k,q%2],[],T,500+q,5,.25,.8,n,10,0,'vsr',BASE).stdout.read().split('\n')
    m=int([l.split() for l in o if l[:2]=='S '][-1][2])-n; t=[(float(l.split()[2]),float(l.split()[8])-n) for l in o if l[:3]=='TR ']; print(json.dumps([k,q,m,t]),flush=True); return k,q,m,t
def cor(x,y):
    a=st.mean(x); b=st.mean(y); return sum((u-a)*(v-b) for u,v in zip(x,y))/(sum((u-a)**2 for u in x)*sum((v-b)**2 for v in y)+1e-9)**.5
with ThreadPoolExecutor(W) as ex: list(ex.map(melt,[(k,q) for q in range(2) for k in ids])); R=list(ex.map(go,[(k,q) for q in range(N) for k in ids]))
c={k:[r for r in R if r[0]==k] for k in ids}; n=min(len(r[3]) for r in R)
print('SD of the end within puzzles %.2f'%st.mean(st.stdev([r[2] for r in v]) for v in c.values()))
for i in range(n):
    x=[r[3][i][1]-st.mean(z[3][i][1] for z in v) for v in c.values() for r in v]; y=[r[2]-st.mean(z[2] for z in v) for v in c.values() for r in v]; print('POINT time %.2f s %.2f mean %+.1f r %.2f'%((i+1)/20,R[0][3][i][0],st.mean(r[3][i][1] for r in R),cor(x,y)))
