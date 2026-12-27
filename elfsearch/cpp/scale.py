"""scale.py WORKERS SEEDS ids T1,T2,.. [KEY=V ...] : scaling law. Melted starts cooled over T seconds (scaled by (n/110)^1.5); prints steps above record per T and the gain per doubling"""
import sys,json,math,statistics as st
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; B=rd(S+'best.csv'); A=json.load(open(S+'starts_all.json'))
W,N=int(sys.argv[1]),int(sys.argv[2]); ids=['scored_'+x for x in sys.argv[3].split(',')]; TT=[float(x) for x in sys.argv[4].split(',')]; X=dict(x.split('=') for x in sys.argv[5:]); eng=X.pop('ENG','vsr'); hi=float(X.pop('HI',1.5))
def go(j):
    t,k,s=j; n=len(B[k]); v=A[k][s%len(A[k])][3]
    o=launch_x(P[k],v,[],t*(n/110)**1.5,70+s,hi,.08,.8,n,10,0,eng,{'VSA_NM':'600','VSA_STAGE':'1','VSA_UP':'.6','VSA_PW':'2','VSA_RL':'0',**X}).stdout.read().split('\n')
    z=[l.split() for l in o if l[:2]=='S ']; r=(t,k,s,int(z[-1][2])-n,100*(int(z[-1][2])/n-1)); print('R',*r[:4],n,flush=True); return r
J=[(t,k,s) for t in sorted(TT,reverse=True) for s in range(N) for k in ids]
with ThreadPoolExecutor(W) as ex: Z=list(ex.map(go,J))
prev=None
for t in sorted(TT):
    e={(k,s):p for a,k,s,_,p in Z if a==t}; m=st.mean(e.values()); d=''
    if prev: q=[(e[i]-prev[1][i])/math.log2(t/prev[0]) for i in e]; d=' per doubling %+.2f +- %.2f'%(st.mean(q),st.stdev(q)/len(q)**.5)
    print('T %6.0f  end %.2f%% above record, best %.2f%s'%(t,m,min(e.values()),d)); prev=(t,e)
