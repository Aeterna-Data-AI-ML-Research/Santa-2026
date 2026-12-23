"""cyc.py WORKERS SECS ids : how fast does a cold run stop finding anything new? new lengths over time from good starts, for several numbers of growth cycles"""
import sys,json,re,statistics as st
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; B=rd(S+'best.csv'); A=json.load(open(S+'starts_all.json')); W,secs=int(sys.argv[1]),float(sys.argv[2]); ids=['scored_'+x for x in sys.argv[3].split(',')]; arms=sys.argv[4:]
def go(j):
    a,k=j; b,*xx=a.split('@'); X=[x for x in A[k] if 3<=x[0]-len(B[k])<=8] or A[k]; v=X[0][3]
    o=launch_x(P[k],v,[],secs,91,.3,.08,.8,len(B[k]),10,0,b,{'VSA_NM':'600','VSA_STAGE':'1',**dict(x.split('=') for x in xx)}).stdout.read().split('\n'); e=[l for l in o if l[:1]=='E'][-1].split(); return a,k,int(e[e.index('min')+1])-len(B[k]),len(v)-len(B[k])
with ThreadPoolExecutor(W) as ex: Z=list(ex.map(go,[(a,k) for k in ids for a in arms]))
f={k:m for a,k,m,s in Z if a==arms[0]}; print('start above record',[s for a,k,m,s in Z if a==arms[0]])
for a in arms: E=[(m,m-f[k]) for b,k,m,s in Z if b==a]; print('%-34s mean above record %.2f instructions, vs first %+.2f +- %.2f'%(a,st.mean(x[0] for x in E),st.mean(x[1] for x in E),st.stdev(x[1] for x in E)/len(E)**.5),[x[0] for x in E])
