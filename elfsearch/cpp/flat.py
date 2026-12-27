"""flat.py WORKERS SECS SEEDS s ids arms.. : relaxation test. Start hot (10 s at s=6 inside the run is not possible, so: start from the record, melt by a short hot run saved in melt.json), then hold s constant; the arm whose shrunk length falls fastest wins"""
import sys,json,os,re,statistics as st
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; B=rd(S+'best.csv'); A=json.load(open(S+'starts_all.json'))
W,T,N,s=int(sys.argv[1]),float(sys.argv[2]),int(sys.argv[3]),float(sys.argv[4]); ids=['scored_'+x for x in sys.argv[5].split(',')]; arms=sys.argv[6:]
BASE={'VSA_NM':'600','VSA_STAGE':'1','VSA_UP':'.6','VSA_PW':'2','VSA_RL':'0','VSA_TR':'1','VSA_DG':'1'}
def melt(j):      # a molten start: 25 s at falling s 8 -> 2.5
    k,q=j; f=S+f'melt_{k}_{q}.json'
    if os.path.exists(f): return
    o=launch_x(P[k],A[k][0][3],[],25,70+q,8,2.5,.8,len(B[k]),10,0,'vsr',{**BASE,'VSA_FLAT':'1'}).stdout.read().split('\n'); z=[l.split() for l in o if l[:2]=='S ']; json.dump(list(map(int,z[-1][3:])),open(f,'w'))
def go(j):
    a,k,q=j; x=dict(z.split('=') for z in a.split('@') if '=' in z); e=a.split('@')[0]; rb=float(x.pop('RB',.8)); x['VSA_TR']='1'
    v=json.load(open(S+f'melt_{k}_{q}.json')); o=launch_x(P[k],v,[],T,q,s,s,rb,1,10,0,e,{**BASE,'VSA_FLAT':'1',**x}).stdout.read()
    tr=[float(l.split()[8])-len(B[k]) for l in o.split('\n') if l[:3]=='TR ']; E=re.search(r'rb (\d+) hit \d+ acc (\d+)',o); ev=re.search(r' ev (\d+)',o); return a,tr,int(E[1]),int(E[2]),int(ev[1])
with ThreadPoolExecutor(W) as ex: list(ex.map(melt,[(k,q) for k in ids for q in range(N)])); R=list(ex.map(go,[(a,k,q) for q in range(N) for k in ids for a in arms]))
for a in arms:
    r=[x for x in R if x[0]==a]; m=min(len(x[1]) for x in r); g=[st.mean(x[1][i] for x in r) for i in range(m)]
    print('%-26s'%a,'above record by twentieths',' '.join('%.0f'%x for x in g[::3]),'| last quarter %.2f +- %.2f'%(st.mean(g[-5:]),st.stdev([st.mean(x[1][-5:]) for x in r])/len(r)**.5 if len(r)>1 else 0),'| rebuild/s %.0f acc %.1f%% ev/s %.0f'%(st.mean(x[2] for x in r)/T,100*sum(x[3] for x in r)/sum(x[2] for x in r),st.mean(x[4] for x in r)/T),flush=True)
