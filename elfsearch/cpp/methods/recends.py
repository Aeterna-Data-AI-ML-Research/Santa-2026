"""recends.py : ends of the record runs since the rebuild by class, and whether their puzzles ever gave us an own win (wins.jsonl, fit_wins.jsonl), with the age of the last one"""
import re,json,collections,sys,os
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
S='/Volumes/pics/kaggle/santa/work/'; C='/Volumes/pics/kaggle/santa/elfsearch/cpp/'; B=rd(S+'live/best.csv'); R=json.load(open(S+'resid.json'))
def cls(k):
    b=[t.bit_length() for t in P[k].targets]; m=sum(b)/len(b); return ('eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny') if R[k][1] else 'mix%d'%(10*int(m//10))
own=collections.defaultdict(list)
for f in ('wins.jsonl','fit_wins.jsonl'):
    for l in open(C+f): d=json.loads(l); own[d['id']].append(d['new'])
T=collections.defaultdict(collections.Counter); n=collections.Counter(); lv=collections.Counter(); wr=0
for l in open(S+'farm/farm.log',errors='replace'):
    m=re.search(r' run (scored_\d+) (\d+) end ([+-]\d+) \[([^\]]*)\]',l)
    if not m or 'rec=1' not in m[4] or 'bench=ms' in m[4]: continue
    k=m[1]; wr+=int(m[2])!=len(B[k]); d=int(m[3]); T[cls(k)]['-' if d<0 else str(min(d,4))]+=1; n[k]+=1; lv['record is ours' if own[k] and min(own[k])==len(B[k]) else 'ours once, now another engine' if own[k] else 'never an own win']+=1
for c,v in sorted(T.items()): t=sum(v.values()); print('%-6s runs %3d | level %2.0f %%, +1 %2.0f %%, +2 %2.0f %%, +3 %2.0f %%, +4 or more %2.0f %%'%(c,t,*[100*v[x]/t for x in '01234']))
print('puzzles',len(n),'runs per puzzle',sorted(collections.Counter(n.values()).items()),'| record length wrong in',wr,'runs'); print('origin of the record:',dict(lv))
