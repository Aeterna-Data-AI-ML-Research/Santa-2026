import json,sys
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'
A=json.load(open(S+'starts_all.json'))
W=[json.loads(l) for f in ('live_wins.jsonl','fit_wins.jsonl') for l in open(HERE+'/'+f)]
for d in W:
    k=d['id']; p=P[k]
    v=set(replay(p,d['p']))-set(p.start_set)-set(p.targets)
    o=[]
    for a in A.get(k,[]):
        q=set(a[3])-set(p.targets); o.append((round(len(v&q)/len(v),2),len(a[3])))
    print(k,d['old'],d['new'],'inner',len(v),'overlap',sorted(o,reverse=True)[:6])
