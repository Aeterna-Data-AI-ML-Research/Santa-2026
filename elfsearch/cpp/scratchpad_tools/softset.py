"""softset.py : test set for "does the number of equal-cost base moves predict an improvable record?".
WON  = programs that our own runs later made shorter (the earlier entry of the puzzle in wins.jsonl), most recent first.
WORN = live records with 6+ plain record-start runs at the current length and no gain. Writes bw/soft_best.csv (id -> program) and bw/soft_set.json."""
import json,csv,sys,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; D='/Volumes/pics/kaggle/santa/elfsearch/cpp/'
W=[json.loads(l) for l in open(D+'wins.jsonl') if l.strip()]; print('wins entries',len(W),'fields',sorted(W[-1].keys()))
by=collections.defaultdict(list)
for w in W: by[w['id']].append(w)
B=rd(S+'live/best.csv'); R=json.load(open(S+'softness_runs.json')); N=int(sys.argv[1]) if len(sys.argv)>1 else 20
won=[]
for k,v in by.items():
    for a,b in zip(v,v[1:]):
        if len(a['p'])==b['old'] and b['new']<b['old'] and 120<=len(a['p'])<=175: won.append((W.index(b),k,a['p']))
won.sort(reverse=True); seen=set(); wonp={}
for _,k,p in won:
    if k not in seen and len(wonp)<N: seen.add(k); wonp[k]=p
worn=[]
for key,v in R.items():
    k,b=key.rsplit('_',1)
    if k in B and len(B[k])==int(b) and len(v)>=6 and min(v)>=0 and k not in wonp and 120<=int(b)<=175: worn.append((len(v),k))
worn.sort(reverse=True); wornk=[k for _,k in worn[:N]]
with open(S+'bw/soft_best.csv','w',newline='') as h:
    c=csv.writer(h); c.writerow(['id','program'])
    for k,p in wonp.items(): c.writerow([k,json.dumps(p,separators=(',',':'))])
    for k in wornk: c.writerow([k,json.dumps(B[k],separators=(',',':'))])
json.dump({'won':list(wonp),'worn':wornk},open(S+'bw/soft_set.json','w'))
print('won',len(wonp),[k[-4:] for k in wonp]); print('worn',len(wornk),[(k[-4:],n) for n,k in worn[:N]])
