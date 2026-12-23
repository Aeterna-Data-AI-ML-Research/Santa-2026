"""collect_s.py DIRS : statistics of the parallel searches; retries the shorter sets that did not fit 48 registers with a longer scheduler run"""
import sys,json,os,collections,random
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
B={k:len(p) for k,p in rd('/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/best.csv').items()}
rj=lambda f:[json.loads(l) for d in sys.argv[1:] if os.path.exists(d+'/'+f) for l in open(d+'/'+f) if l.strip()]
R,U,W=rj('runs.jsonl'),rj('unsched.jsonl'),rj('wins.jsonl'); print('runs',len(R),'CPU hours %.1f'%(sum(r[8] for r in R)/3600),'gains',[(w['id'],w['old'],w['new']) for w in W]); print('shorter but did not fit',sorted({(u['id'],u['n'],u['best']) for u in U}))
T=collections.defaultdict(list)
for r_ in R:
    k,b,s,m,e,hi,rb,pn,t,f=r_[:10]; kind=r_[10] if len(r_)>10 else '-'; nm=r_[11] if len(r_)>11 else '-'
    for key in (('start',kind),('nm',nm),('hi/'+kind,hi),('rb',rb),('pn',pn),('length',b//50*50),('time',round(t/(600*(b/100)**2),1))): T[key].append((e-b,m<b))
for k in sorted(T,key=str): x=T[k]; print(k,'n',len(x),'end above best %.2f'%(sum(a for a,_ in x)/len(x)),'ended at best',sum(a==0 for a,_ in x),'shorter',sum(c for _,c in x))
print('closest',sorted((r[4]-r[1],r[0],r[1]) for r in R)[:12])
def fit(u):
    p=P[u['id']]; s=starts_of(p); t=list(p.targets); v=u['vals']; o=subprocess.run(['nice','-n','15',HERE+'/sched','60',str(random.randrange(1,10**6))],input=' '.join(map(str,[u['id'],p.limit,len(s),*s,len(t),*t,len(v),*v]))+'\n',capture_output=True,text=True).stdout
    if o[:1]!='P': return None
    x=o.split('|')[1].split(); q=[[x[i],*map(int,x[i+1:i+4])] for i in range(0,len(x),4)]; return {'id':u['id'],'p':q} if is_valid(p,q) else None
U=sorted((u for u in U if u['n']<B[u['id']]),key=lambda u:u['n']-B[u['id']])[:24]
with ThreadPoolExecutor(3) as ex: G=[g for g in ex.map(fit,U) if g]
open('retry_wins.jsonl','w').writelines(json.dumps(g)+'\n' for g in G); print('retried',len(U),'now fit',[(g['id'],B[g['id']],len(g['p'])) for g in G])
