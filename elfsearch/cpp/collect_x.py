"""Collect the private search run: merge wins, retry unscheduled shorter sets with ./sched, print statistics per setting."""
import sys,json,os,collections
D=sys.argv[1]; sys.argv=['x','1','1','1','1','gap']
from recomb import *
rj=lambda f:[json.loads(l) for l in open(D+'/'+f) if l.strip()] if os.path.exists(D+'/'+f) else []
R,U,Wn=rj('runs.jsonl'),rj('unsched.jsonl'),rj('wins.jsonl'); print('runs',len(R),'wins on Kaggle',[(w['id'],w['old'],w['new']) for w in Wn],'unscheduled shorter sets',len(U),'puzzles',sorted({(u['id'],u['n'],u['best']) for u in U}))
S=collections.defaultdict(list)
for k,b,s,m,hi,px,t,sc in R:
    for key in (('hi,px',hi,px),('secs',t//100*100),('len',b//50*50),('start above best',s>b)): S[key].append((m-b,m<b))
for k in sorted(S,key=str): x=S[k]; print(k,'n',len(x),'mean above best %.2f'%(sum(a for a,_ in x)/len(x)),'at best',sum(a==0 for a,_ in x),'shorter',sum(c for _,c in x))
by=collections.defaultdict(list)
for u in U: by[u['id']].append((u['n'],u['vals']))
for k,v in by.items():
    v.sort(key=lambda x:x[0]); fs=fit(k,[x[1] for x in v[:10]],20); print(k,'retry',[x[0] for x in v[:10]],'fits',[len(q) for q in fs])
    for q in fs:
        if len(q)<B[k]: B[k]=len(q); Wn.append({'id':k,'p':q})
open('kaggle_wins.jsonl','w').writelines(json.dumps(w)+'\n' for w in Wn)
