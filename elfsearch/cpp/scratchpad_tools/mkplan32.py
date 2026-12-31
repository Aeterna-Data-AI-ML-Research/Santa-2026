"""mkplan32.py N : reheat plan for Kaggle round N: never-improved records of the classes where exploring pays (eq39, mixed 30-49 bits), fewest tries first; 32 per notebook, 8 runs per core."""
import sys,json,re,glob,collections,random
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; N=int(sys.argv[1])
B=rd(S+'live/best.csv'); R=json.load(open(S+'resid.json'))
def cls(k):
    p=P[k]; b=[t.bit_length() for t in p.targets]; m=sum(b)/len(b)
    if R[k][1]: return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix%d'%(10*int(m//10))
own=set()
for l in open('/Volumes/pics/kaggle/santa/elfsearch/cpp/wins.jsonl'):
    try: own.add(json.loads(l)['id'])
    except Exception: pass
tries=collections.Counter()
for l in open(S+'farm/farm.log'):
    if ' run scored_' in l and 'lns' not in l and 'st1' not in l and 'st2' not in l: tries[l.split()[2]]+=1
for f in glob.glob(S+'plan_r2[7-9]_?.json')+glob.glob(S+'plan_r3?_?.json'):
    if '_r%d_'%N in f: continue
    o=json.load(open(f))['order']; o=o[0] if o and isinstance(o[0],list) else o
    for k in o: tries[k]+=1
pool=[k for k in sorted(B) if k not in own and cls(k) in ('eq39','mix30','mix40') and 100<=len(B[k])<=230]
random.seed(N); random.shuffle(pool); pool.sort(key=lambda k:(tries[k],0 if cls(k)=='eq39' else 1))
pick=pool[:128]; print('pool',len(pool),'tries of the picked:',sorted(collections.Counter(tries[k] for k in pick).items()),'classes',sorted(collections.Counter(cls(k) for k in pick).items()))
for q in range(4):
    o=pick[q::4]; json.dump({'his':0.68,'los':0.25,'runs':8,'reheat':1,'order':[o],'opt':{'VSA_UP':'.0375','A40':'99','A60':'99'}},open(S+'plan_r%d_%d.json'%(N,q+1),'w')); print(q+1,len(o),o[:5])
