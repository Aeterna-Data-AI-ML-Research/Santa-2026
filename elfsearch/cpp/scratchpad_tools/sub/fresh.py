"""fresh.py : reheat win rate by what happened to the record since the previous run on that puzzle (farm.log order): public drop, own win, nothing, first run."""
import sys,json,re,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
R=json.load(open(S+'resid.json'))
def cls(k):
    p=P[k]; b=[t.bit_length() for t in p.targets]; m=sum(b)/len(b)
    if R[k][1]: return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix%d'%(10*int(m//10))
own=collections.defaultdict(set)
for l in open('/Volumes/pics/kaggle/santa/elfsearch/cpp/wins.jsonl'):
    try: w=json.loads(l); own[w['id']].add(w['new'])
    except Exception: pass
last={}; since={}; T=collections.defaultdict(lambda:[0,0,0]); TC=collections.defaultdict(lambda:[0,0,0])
for l in open(S+'farm/farm.log'):
    if ' run scored_' not in l or 'lns' in l or 'big=' in l or 'st1' in l or 'st2' in l or ('feed=' in l and 'rec_' not in l): continue
    a=l.split(); k=a[2]; n0=int(a[3])
    try: e=int(a[5])
    except Exception: continue
    pr=[x for x in a if re.fullmatch(r'\d\.\d+:\d+\.\d',x)]
    if not pr or float(pr[0].split(':')[0])>0.8: continue            # standard reheats only
    if k not in last: st='first run in the log'; since[k]=0
    elif n0<last[k]:
        st='record fell by our engine' if n0 in own[k] else 'record fell by a public notebook'; since[k]=0
    else: st=None
    since[k]=since.get(k,0)+1
    if st is None: st='no change, run %s since the last change'%(since[k] if since[k]<4 else '4+')
    elif 'fell' in st: pass
    last[k]=n0; t=T[st]; t[0]+=1; t[1]+=e<0; t[2]+=-e if e<0 else 0
    c=cls(k); t=TC[(st.split(',')[0] if 'no change' in st else st,c)]; t[0]+=1; t[1]+=e<0; t[2]+=-e if e<0 else 0
for st in sorted(T): t=T[st]; print('%-48s runs %4d  wins %3d (%4.1f%%)  steps %3d'%(st,*t[:2],100*t[1]/t[0],t[2]))
print()
for (st,c) in sorted(TC):
    t=TC[(st,c)]
    if t[0]>=15 and 'fell' in st: print('%-34s %-6s runs %4d  wins %3d (%4.1f%%)  steps %3d'%(st,c,*t[:2],100*t[1]/t[0],t[2]))
