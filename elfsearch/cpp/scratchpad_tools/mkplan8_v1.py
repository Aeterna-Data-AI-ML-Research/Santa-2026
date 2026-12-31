"""mkplan8.py LABEL RUNS [NLISTS] : reheat plan for the extra Kaggle notebooks (user, 30 Dec: "Create them"): never-improved records of the classes where exploring pays
(eq39, mixed 30-49 bits), fewest earlier tries first, none that another plan of the last rounds or the bench queue already holds for today. Writes plan_rLABEL.json with NLISTS lists of 4*RUNS ids."""
import sys,json,re,glob,collections,random
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; LAB=sys.argv[1]; RUNS=int(sys.argv[2]); NL=int(sys.argv[3]) if len(sys.argv)>3 else 4
B=rd(S+'live/best.csv'); R=json.load(open(S+'resid.json'))
def cls(k):
    p=P[k]; b=[t.bit_length() for t in p.targets]; m=sum(b)/len(b)
    if R[k][1]: return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix%d'%(10*int(m//10))
own=set()
for l in open('/Volumes/pics/kaggle/santa/elfsearch/cpp/wins.jsonl'):
    try: own.add(json.loads(l)['id'])
    except Exception: pass
tries=collections.Counter(); busy=set()
for l in open(S+'farm/farm.log'):
    if ' run scored_' in l and 'lns' not in l and 'st1' not in l and 'st2' not in l: tries[l.split()[2]]+=1
for l in open(S+'farm/queue.txt'):
    if l.strip() and 'bench=m20' not in l: busy.add('scored_'+l.split()[0])   # the bench's own mix20 lines do not block a Kaggle try
skip=sys.argv[4].split(',') if len(sys.argv)>4 else []
for f in glob.glob(S+'plan_r2[7-9]*.json')+glob.glob(S+'plan_r3*.json'):
    nm=f.split('plan_r')[-1].split('.')[0]
    if nm==LAB or 'arms' in nm: continue
    for o in json.load(open(f))['order']:
        for k in (o if isinstance(o,list) else [o]):
            tries[k]+=1
            if nm.split('_')[0] in skip: busy.add(k)
CL=tuple(sys.argv[5].split(',')) if len(sys.argv)>5 else ('eq39','mix30','mix40')   # 5th argument: classes, e.g. eq39,mix20,mix30,mix40
pool=[k for k in sorted(B) if k not in own and k not in busy and cls(k) in CL and (60 if 'mix20' in CL else 100)<=len(B[k])<=230]
random.seed(len(LAB)*1000+RUNS); random.shuffle(pool); pool.sort(key=lambda k:(tries[k],0 if cls(k)=='eq39' else 1))
n=NL*4*RUNS; pick=pool[:n]; print('pool',len(pool),'needed',n,'tries of the picked:',sorted(collections.Counter(tries[k] for k in pick).items()),'classes',sorted(collections.Counter(cls(k) for k in pick).items()))
json.dump({'his':0.68,'los':0.25,'runs':RUNS,'reheat':1,'order':[pick[q::NL] for q in range(NL)],'opt':{'VSA_UP':'.0375','A40':'99','A60':'99'}},open(S+'plan_r%s.json'%LAB,'w'))
for q in range(NL): print(q+1,len(pick[q::NL]),pick[q::NL][:5])
