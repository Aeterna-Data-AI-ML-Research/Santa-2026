"""cyc.py WORKERS SECS ids : how fast does a cold run stop finding anything new? new lengths over time from good starts, for several numbers of growth cycles"""
import sys,json,re,statistics as st
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; B=rd(S+'best.csv'); A=json.load(open(S+'starts_all.json')); W,secs,NS=int(sys.argv[1]),float(sys.argv[2]),int(sys.argv[3]); ids=['scored_'+x for x in sys.argv[4].split(',')]; arms=sys.argv[5:]
def go(j):
    a,k,sd=j; b,*xx=a.split('@'); X=[x for x in A[k] if 2<=x[0]-len(B[k])<=7] or A[k]; v=X[sd%len(X)][3]
    o=launch_x(P[k],v,[],secs*(len(B[k])/110)**1.5,91+sd,.3,.08,.8,len(B[k]),10,0,b,{'VSA_NM':'600','VSA_STAGE':'1','VSA_TR':'1',**dict(x.split('=') for x in xx)}).stdout.read().split('\n'); z=[l.split() for l in o if l[:2]=='S '][-1]; T=[float(m[1]) for l in o for m in [re.match(r'TR s \S+ n .* shr (\S+) min',l)] if m]; n=len(B[k]); return a,(k,sd),int(z[2])-n,len(v)-n,100*(st.mean(T[11:16])/n-1) if len(T)>15 else 0
with ThreadPoolExecutor(W) as ex: Z=list(ex.map(go,[(a,k,sd) for sd in range(NS) for k in ids for a in arms]))
f={k:(m,l) for a,k,m,s,l in Z if a==arms[0]}; print('start above record',[s for a,k,m,s,l in Z if a==arms[0]])
for a in arms: E=[(m,m-f[k][0],l-f[k][1]) for b,k,m,s,l in Z if b==a]; q=lambda i:(st.mean(x[i] for x in E),st.stdev(x[i] for x in E)/len(E)**.5); print('%-30s end above record %.2f, vs first %+.2f +- %.2f | level while cooling vs first %+.2f +- %.2f | at or below record %d of %d'%(a,q(0)[0],*q(1),*q(2),sum(x[0]<=0 for x in E),len(E)))
