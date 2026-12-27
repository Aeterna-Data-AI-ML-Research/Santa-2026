"""scale2.py WORKERS SEEDS ids SECS1,SECS2.. [KEY=V..] : from-scratch runs (heated to HI) with real CPU seconds; one line per run, summary at the end"""
import sys,json,math,time,statistics as st
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; B=rd(S+'best.csv'); A=json.load(open(S+'starts_all.json'))
W,N=int(sys.argv[1]),int(sys.argv[2]); ids=['scored_'+x for x in sys.argv[3].split(',')]; TT=[float(x) for x in sys.argv[4].split(',')]; X=dict(x.split('=') for x in sys.argv[5:]); eng=X.pop('ENG','vsr'); HI=float(X.pop('HI',8)); LO=float(X.pop('LO',.08)); RB=float(X.pop('RB',.8)); SEED=int(X.pop('SEED',0))
def go(j):
    t,k,s=j; n=len(B[k]); v=A[k][s%len(A[k])][3]
    o=launch_x(P[k],v,[],t,900+SEED+s,HI,LO,RB,n,10,0,eng,{'VSA_NM':'600','VSA_STAGE':'1','VSA_UP':'.6','VSA_PW':'2','VSA_RL':'0','VSA_TR':'1',**X}).stdout.read().split('\n')
    z=[l.split() for l in o if l[:2]=='S ']; m=int(z[-1][2]); tr=[l.split() for l in o if l[:3]=='TR ']; print('R',int(t),k,s,m-n,n,'%.1f%%'%(100*(m/n-1)),' '.join(x[2]+':'+x[8] for x in tr[::3]),flush=True)
    for l in o:
        if l[:2]=='V ' and int(l.split()[2])<n: open(HERE+'/scale_wins.txt','a').write(l+'\n'); print('BELOW',k,l.split()[2],n,flush=True)
    return t,k,s,100*(m/n-1)
J=[(t,k,s) for s in range(N) for t in sorted(TT,reverse=True) for k in ids]
with ThreadPoolExecutor(W) as ex: Z=list(ex.map(go,J))
prev=None
for t in sorted(TT):
    e={(k,s):p for a,k,s,p in Z if a==t}; d=''
    if prev: q=[(e[i]-prev[1][i])/math.log2(t/prev[0]) for i in e]; d='  per doubling %+.2f +- %.2f'%(st.mean(q),st.stdev(q)/len(q)**.5)
    print('SUM T %5.0f end %.2f%% above record%s'%(t,st.mean(e.values()),d)); prev=(t,e)
