"""mkplan8.py LABEL RUNS [NLISTS] [SKIPROUNDS] [CLASSES] : reheat plan for a Kaggle round, written when the round starts. Version 2 (30 Dec 12:30; version 1 is mkplan8_v1.py).
Pool = live records of 100-230 steps in the classes where our engine wins (eq39, mix30, mix40), INCLUDING puzzles our engine won on before, ranked by the number of
record-start runs already spent on the record AT ITS CURRENT LENGTH (farm.log + every saved Kaggle log): fewest first. Measured on 1,100 farm runs (yield3.py): 7 % wins per run
at 0 such tries, 6 % at 1, 4-6 % at 2-5, 0 of 41 at 6 or more; the old rule (never-improved records by total tries) gave 4 wins in 409 Kaggle runs in rounds 28-31.
mix20 is dropped even when asked for: 0 wins in 62 runs (bench batch m20, 30 Dec). Writes plan_rLABEL.json with NLISTS lists of 4*RUNS ids."""
import sys,json,re,glob,collections,random
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; LAB=sys.argv[1]; RUNS=int(sys.argv[2]); NL=int(sys.argv[3]) if len(sys.argv)>3 else 4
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
        if m.group(0) in seen: continue      # the live copy of a log repeats the saved one
        seen.add(m.group(0)); k=m.group(1); tot[k]+=1
        if k in B and int(m.group(2))==len(B[k]): same[k]+=1
for l in open(S+'farm/queue.txt'):
    if l.strip() and 'bench=m20' not in l: busy.add('scored_'+l.split()[0])   # today's bench lines keep their puzzles
skip=sys.argv[4].split(',') if len(sys.argv)>4 else []
for f in glob.glob(S+'plan_r3*.json'):
    nm=f.split('plan_r')[-1].split('.')[0]
    if nm==LAB or 'arms' in nm or nm.split('_')[0] not in skip: continue
    for o in json.load(open(f))['order']:
        for k in (o if isinstance(o,list) else [o]): busy.add(k)     # a round that is still running or has just ended
CL=tuple(c for c in (sys.argv[5].split(',') if len(sys.argv)>5 else ('eq39','mix30','mix40')) if c!='mix20')
pool=[k for k in sorted(B) if k not in busy and cls(k) in CL and 100<=len(B[k])<=230]
random.seed(len(LAB)*1000+RUNS+len(pool)); random.shuffle(pool); pool.sort(key=lambda k:(same[k],tot[k]))
n=NL*4*RUNS; pick=pool[:n]
print('pool',len(pool),'needed',n,'| tries at the current length, picked:',sorted(collections.Counter(same[k] for k in pick).items()),'| whole pool:',sorted(collections.Counter(min(same[k],6) for k in pool).items()),'| classes',sorted(collections.Counter(cls(k) for k in pick).items()))
json.dump({'his':0.68,'los':0.25,'runs':RUNS,'reheat':1,'order':[pick[q::NL] for q in range(NL)],'opt':{'VSA_UP':'.0375','A40':'99','A60':'99'}},open(S+'plan_r%s.json'%LAB,'w'))
for q in range(NL): print(q+1,len(pick[q::NL]),pick[q::NL][:5])
