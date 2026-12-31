"""mkround.py N : plan for Kaggle round N, written when the round starts (called as PRE by nextr_c.sh). The mode is read from scratchpad file roundmode:
  rr  = production round-robin: 128 records with the fewest record-start runs at their current length, 8 runs per core (as mkplan8.py version 2).
  len = PAIRED RUN-LENGTH TEST (30 Dec): the 32 least-tried records; notebooks 1 and 2 give each ONE run of double length (4 runs per core),
        notebooks 3 and 4 give the same records TWO standard runs (8 runs per core). Equal CPU time per arm. Why: reheat length was only ever tested
        downward (half length won 5.6 steps per 100 CPU h against 10.0), from-scratch ends fall 0.7 steps per doubling, and standard reheats end +1 on average.
  long = every notebook double length on 64 records (use if the test says long wins).
Pool and ranking: classes eq39 / mix30 / mix40, 100-230 steps, fewest runs at the current record length first (farm.log + all saved Kaggle logs)."""
import sys,os,json,re,glob,collections,random
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; N=sys.argv[1]
MODE=(open(S+'roundmode').read().split() or ['rr'])[0] if os.path.exists(S+'roundmode') else 'rr'
B=rd(S+'live/best.csv'); R=json.load(open(S+'resid.json'))
def cls(k):
    p=P[k]; b=[t.bit_length() for t in p.targets]; m=sum(b)/len(b)
    if R[k][1]: return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix%d'%(10*int(m//10))
same=collections.Counter(); tot=collections.Counter(); busy=set()
for l in open(S+'farm/farm.log',errors='replace'):
    m=re.match(r'\d\d:\d\d run (scored_\d+) (\d+) end [+-]\d+ \[([^\]]*)\]',l)
    if not m or any(x in m.group(3) for x in ('lns','st1','st2','feed')): continue
    k=m.group(1); tot[k]+=1
    if k in B and int(m.group(2))==len(B[k]): same[k]+=1
seen=set()
for f in glob.glob(S+'r[0-9]*logs/s*.txt')+glob.glob(S+'live/logs/s[1-8].txt'):
    for m in re.finditer(r'^runf? (scored_\d+) (\d+) .*wall (\d+)',open(f,errors='replace').read(),re.M):
        if m.group(0) in seen: continue
        seen.add(m.group(0)); k=m.group(1); tot[k]+=1
        if k in B and int(m.group(2))==len(B[k]): same[k]+=1
for l in open(S+'farm/queue.txt'):
    if l.strip(): busy.add('scored_'+l.split()[0])       # today's bench lines keep their puzzles
pool=[k for k in sorted(B) if k not in busy and cls(k) in ('eq39','mix30','mix40') and 100<=len(B[k])<=230]
random.seed(int(re.sub(r'\D','',N) or 0)*7919+len(pool)); random.shuffle(pool); pool.sort(key=lambda k:(same[k],tot[k]))
base={'his':0.68,'los':0.25,'reheat':1,'opt':{'VSA_UP':'.0375','A40':'99','A60':'99'}}
for q in '1234':
    f=S+'plan_r%s_%s.json'%(N,q)
    if os.path.exists(f): os.remove(f)                    # no stale per-notebook plan from another mode
def show(tag,ids): print(tag,len(ids),'records | tries at the current length:',sorted(collections.Counter(same[k] for k in set(ids)).items()),'| classes',sorted(collections.Counter(cls(k) for k in set(ids)).items()))
if MODE=='len':
    A=pool[:32]; h=[A[:16],A[16:]]; show('length test',A)
    json.dump(dict(base,runs=8,order=[h[0]*2,h[1]*2,h[0]*2,h[1]*2]),open(S+'plan_r%s.json'%N,'w'))
    for q,(runs,ids) in enumerate(((4,h[0]),(4,h[1]),(8,h[0]*2),(8,h[1]*2)),1): json.dump(dict(base,runs=runs,order=[ids]),open(S+'plan_r%s_%d.json'%(N,q),'w'))
    json.dump({'round':N,'mode':'len','long':{'1':h[0],'2':h[1]},'std':{'3':h[0],'4':h[1]}},open(S+'lentest_r%s.json'%N,'w'))
elif MODE=='long':
    A=pool[:64]; show('all long',A); json.dump(dict(base,runs=4,order=[A[q::4] for q in range(4)]),open(S+'plan_r%s.json'%N,'w'))
else:
    A=pool[:128]; show('round-robin',A); json.dump(dict(base,runs=8,order=[A[q::4] for q in range(4)]),open(S+'plan_r%s.json'%N,'w'))
print('round',N,'mode',MODE,'pool',len(pool))
