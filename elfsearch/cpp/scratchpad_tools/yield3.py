"""yield3.py : win rate of record-start runs (farm.log) by 'tries at the SAME record length' and by 'our engine has a win on this puzzle' (wins.jsonl), classes eq39 mix30 mix40."""
import sys,json,re,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; R=json.load(open(S+'resid.json'))
def cls(k):
    p=P[k]; b=[t.bit_length() for t in p.targets]; m=sum(b)/len(b)
    if R[k][1]: return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix%d'%(10*int(m//10))
own=collections.Counter()
for l in open('/Volumes/pics/kaggle/santa/elfsearch/cpp/wins.jsonl'):
    try: own[json.loads(l)['id']]+=1
    except Exception: pass
same=collections.Counter(); lens=collections.defaultdict(set); T=collections.defaultdict(lambda:[0,0,0,0.0])
bk=lambda n:'0' if n==0 else '1' if n==1 else '2' if n==2 else '3-5' if n<6 else '6+'
for l in open(S+'farm/farm.log',errors='replace'):
    m=re.match(r'(\d\d:\d\d) run (scored_\d+) (\d+) end ([+-]\d+) \[([^\]]*)\].*wall (\d+)',l)
    if not m: continue
    o=m.group(5)
    if 'lns' in o or 'st1' in o or 'st2' in o or 'feed' in o: continue
    if 'rec=1' not in o and 'reheat' not in o and 'hi=0.68' not in o: continue
    k=m.group(2); L=int(m.group(3)); e=int(m.group(4)); w=int(m.group(6)); c=cls(k)
    if c not in ('eq39','mix30','mix40'): continue
    drops=len([x for x in lens[k] if x>L])   # how many longer records of this puzzle the log has seen = record changes so far
    for key in (('own wins: '+('0' if not own[k] else '1' if own[k]==1 else '2+'),'tries at this length '+bk(same[(k,L)])),('record changes seen: '+('0' if not drops else '1+'),'tries at this length '+bk(same[(k,L)])),('own wins: '+('0' if not own[k] else '1' if own[k]==1 else '2+'),'all')):
        t=T[key]; t[0]+=1; t[3]+=w/3600.
        if e<0: t[1]+=1; t[2]-=e
    same[(k,L)]+=1; lens[k].add(L)
for key in sorted(T):
    t=T[key]; print('%-24s %-26s runs %4d wins %3d (%4.1f%%) per 100 CPU h %5.1f'%(key[0],key[1],t[0],t[1],100.*t[1]/t[0],100*t[2]/max(t[3],1e-9)))
print('puzzles with own wins:',len(own),'| two or more:',sum(1 for k in own if own[k]>1))
