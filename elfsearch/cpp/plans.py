"""plans.py WORKERS SECS SEEDS arms.. : accepted rebuilds per CPU second by chain length on 200+ puzzles with 48-60 bit random targets"""
import sys,json,re,statistics as st,collections
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; B=rd(S+'best.csv'); A=json.load(open(S+'starts_all.json')); D=json.load(open(S+'bound.json'))
K=sorted(k for k in D if D[k][4]<1.5 and 195<=len(B[k])<=260 and A.get(k)); K=K[3::len(K)//4][:4]
def go(j):
    a,k,s=j; e,*x=a.split('@'); x=dict(q.split('=') for q in x); rb=float(x.pop('RB',.8)); v=A[k][-1][3]
    o=launch_x(P[k],v,[],float(sys.argv[2]),s,3,.08,rb,len(B[k]),10,0,e,{'VSA_NM':'600','VSA_STAGE':'1','VSA_UP':'.6','VSA_RL':'0','VSA_DG':'1',**x}).stdout.read()
    c=dict((int(q),int(n)) for q,n in re.findall(r'(\d+):(\d+)',re.search(r'DG k calls(.*)',o)[1])); t={int(n):int(u) for n,u,f in re.findall(r'(\d+):(\d+)/(\d+)',re.search(r'DG tried/failed by n(.*)',o)[1])}; z=[l.split() for l in o.split('\n') if l[:2]=='S ']
    return a,c,t,int(z[-1][2])-len(B[k])
print([(k,len(B[k]),round(D[k][3])) for k in K])
with ThreadPoolExecutor(int(sys.argv[1])) as ex: R=list(ex.map(go,[(a,k,s) for s in range(int(sys.argv[3])) for k in K for a in sys.argv[4:]]))
for a in sys.argv[4:]:
    r=[x for x in R if x[0]==a]; c=collections.Counter(); t=collections.Counter()
    for _,x,y,_ in r: c.update(x); t.update(y)
    s=len(r)*float(sys.argv[2]); print('%-30s calls/s k>=4 %5.1f | accepted per 100 s: 1-2: %5.0f  3: %4.0f  4: %4.0f  5: %4.0f  6: %4.0f | end above record %+.1f'%(a,sum(c[i] for i in range(4,16))/s,*(100*x/s for x in (t[1]+t[2],t[3],t[4],t[5],t[6])),st.mean(x[3] for x in r)),flush=True)
