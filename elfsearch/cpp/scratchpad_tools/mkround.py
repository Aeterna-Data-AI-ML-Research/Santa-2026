"""mkround.py N : plan for Kaggle round N, written when the round starts (called as PRE by nextr_c.sh). The mode is read from scratchpad file roundmode:
  rr  = production round-robin: 128 records with the fewest record-start runs at their current length, 8 runs per core (as mkplan8.py version 2).
  len = PAIRED RUN-LENGTH TEST (30 Dec): the 32 least-tried records; notebooks 1 and 2 give each ONE run of double length (4 runs per core),
        notebooks 3 and 4 give the same records TWO standard runs (8 runs per core). Equal CPU time per arm. Why: reheat length was only ever tested
        downward (half length won 5.6 steps per 100 CPU h against 10.0), from-scratch ends fall 0.7 steps per doubling, and standard reheats end +1 on average.
  long = every notebook double length on 64 records (use if the test says long wins).
Pool and ranking (version 2, 30 Dec 15:20): classes eq39 / mix30 / mix40, 120-230 steps, ranked by yield tier (see tier()), then fewest runs at the current record length (farm.log + all saved and live Kaggle logs). Version 1 is mkround_v1.py."""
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
saved=collections.Counter(); live=collections.Counter()   # 30 Dec 15:20 FIX: saved round logs are JSON-wrapped, so '^run' never matched them and every finished Kaggle run was left out
for f in glob.glob(S+'r[0-9]*logs/s*.txt')+glob.glob(S+'live/logs/s[1-8].txt'):
    for m in re.finditer(r'\brunf? (scored_\d+) (\d+) [^\n]*?wall (\d+)',open(f,errors='replace').read()): (live if '/live/' in f else saved)[m.group(0)]+=1
for txt,n in list(saved.items())+[(x,n) for x,n in live.items() if x not in saved]:
    k,b=txt.split()[1:3]; tot[k]+=n
    if k in B and int(b)==len(B[k]): same[k]+=n
BUSYN=int(open(S+'roundbusy').read().split()[0]) if os.path.exists(S+'roundbusy') else 1<<30   # 31 Dec 18:15: only the first BUSYN bench lines (what the bench reaches during the round) keep their puzzles; before, all 1,000+ queued lines did and Kaggle was left with 40 mostly worn records
for _i,l in enumerate(l for l in open(S+'farm/queue.txt') if l.strip()):
    if _i>=BUSYN: break
    busy.add('scored_'+l.split()[0])
def tier(k):   # 30 Dec 15:20, from yield4.py / yield5.py (home runs): 100-119 steps never wins (0 of 122) -> left out; 6+ runs at the current length 1.4%;
    L=len(B[k]); n=same[k]   # 160+ with under 6 runs 8%; 140-159 with under 3 runs 6.7%, with 3-5 runs 3.3%; 120-139 3.1%
    if MODE=='long': return 0 if L>=140 else 1
    return 4 if n>=6 else 0 if L>=160 else (1 if n<3 else 2) if L>=140 else 3
_bf=open(S+'roundbusy').read().split() if os.path.exists(S+'roundbusy') else []; BUSYF=float(_bf[1]) if len(_bf)>1 else None; softbusy=set()   # 1 Jan: second number in roundbusy = the bench's puzzles are not excluded, their rate is multiplied by it (the good pool is about 100 records; bench and Kaggle must share it)
if BUSYF is not None: softbusy=set(busy); busy=set()
pool=[k for k in sorted(B) if k not in busy and cls(k) in ('eq39','mix30','mix40') and 120<=len(B[k])<=230]
random.seed(int(re.sub(r'\D','',N) or 0)*7919+len(pool)); random.shuffle(pool); pool.sort(key=lambda k:(tier(k),same[k],tot[k]))
PF=S+'round_pool.txt'     # 30 Dec 19:20: records made shorter by a public merge (first runs at a new length) go first, least-tried and longest first, until they have 6 runs
if os.path.exists(PF):
    fr=[k for k in open(PF).read().split() if k in B and same[k]<6]; fr.sort(key=lambda k:(same[k],-len(B[k])))
    import re as _re      # 31 Dec: records that a later public merge made shorter (pfwatch.py notes them in night/chain.log) count as fresh too
    pf=['scored_'+x for l in open(S+'night/chain.log',errors='replace') if 'public-fresh records queued' in l for x in _re.findall(r'\b\d{4}\b',l.split(':',2)[-1])]
    fr+=[k for k in dict.fromkeys(pf) if k in B and k not in fr and len(B[k])>=120 and same[k]<6]; fr.sort(key=lambda k:(same[k],-len(B[k])))
    pool=fr+[k for k in pool if k not in fr]; print('fresh records from round_pool.txt in front:',len(fr))
try:      # 1 Jan: rank by the measured win rate per run (prio.py: class, earlier wins of the puzzle, tries at the current length); the order above is kept inside equal rates
    os.system('cd %s && python3 -I softness.py >/dev/null 2>&1 && python3 -I prio.py >/dev/null 2>&1'%S); _pr=json.load(open(S+'prio.json')); pool.sort(key=lambda k:-_pr.get(k,0)*(BUSYF if k in softbusy else 1))
    print('priority ranking: pool records at 3 % or more per run:',sum(1 for k in pool if _pr.get(k,0)>=.03),'| expected wins per 100 runs on the first 48 records: %.1f'%(100*sum(_pr.get(k,0) for k in pool[:48])/max(1,len(pool[:48]))))
except Exception as e: print('priority ranking failed:',e)
print('pool by yield tier (0 best, 4 = worn):',sorted(collections.Counter(tier(k) for k in pool).items()))
base={'his':0.68,'los':0.25,'reheat':1,'opt':{'VSA_UP':'.0375','A40':'99','A60':'99'}}
for q in '1234':
    f=S+'plan_r%s_%s.json'%(N,q)
    if os.path.exists(f): os.remove(f)                    # no stale per-notebook plan from another mode
def show(tag,ids): print(tag,len(ids),'records | lengths',sorted(collections.Counter(len(B[k])//20*20 for k in set(ids)).items()),'| tiers',sorted(collections.Counter(tier(k) for k in set(ids)).items()),'| tries at the current length:',sorted(collections.Counter(same[k] for k in set(ids)).items()),'| classes',sorted(collections.Counter(cls(k) for k in set(ids)).items()))
if MODE=='len':
    A=pool[:32]; h=[A[:16],A[16:]]; show('length test',A)
    json.dump(dict(base,runs=8,order=[h[0]*2,h[1]*2,h[0]*2,h[1]*2]),open(S+'plan_r%s.json'%N,'w'))
    for q,(runs,ids) in enumerate(((4,h[0]),(4,h[1]),(8,h[0]*2),(8,h[1]*2)),1): json.dump(dict(base,runs=runs,order=[ids]),open(S+'plan_r%s_%d.json'%(N,q),'w'))
    json.dump({'round':N,'mode':'len','long':{'1':h[0],'2':h[1]},'std':{'3':h[0],'4':h[1]}},open(S+'lentest_r%s.json'%N,'w'))
elif MODE=='short':     # 2 Jan 01:35: runs stop at 40 % of the cooling (VSA_STRETCH): 20 runs per core instead of 8; the 128 best-ranked records, the best 64 three times, the next 64 twice
    A=pool[:128]; show('short runs',A); json.dump(dict(base,opt=dict(base['opt'],VSA_STRETCH='2.5'),runs=20,order=[A[q::4]+A[:64][q::4]+A[q::4]+A[:64][q::4][:0]+A[:64][q::4][:0] for q in range(4)]),open(S+'plan_r%s.json'%N,'w'))
elif MODE=='top2':     # 31 Dec 03:40: the 64 best-ranked records (fresh ones first), TWO standard runs each: a second run on a fresh record (about 8 % per run) beats a first run on a worn one (1-3 %)
    A=pool[:64]; show('top 64 twice',A); json.dump(dict(base,runs=8,order=[A[q::4]*2 for q in range(4)]),open(S+'plan_r%s.json'%N,'w'))
elif MODE=='long':
    A=pool[:64]; show('all long',A); json.dump(dict(base,runs=4,order=[A[q::4] for q in range(4)]),open(S+'plan_r%s.json'%N,'w'))
else:
    A=pool[:128]; show('round-robin',A); json.dump(dict(base,runs=8,order=[A[q::4] for q in range(4)]),open(S+'plan_r%s.json'%N,'w'))
print('round',N,'mode',MODE,'pool',len(pool))
if os.path.exists(S+'rounddz'):      # 31 Dec: one notebook of the round runs the DESCENT of other lineages' longer programs (mkround_dz.py writes plan_rN_Q.json; any failure leaves the normal plan in place)
    try:
        import subprocess
        _o=subprocess.run([sys.executable,'-I',S+'mkround_dz.py',str(N)],capture_output=True,text=True,timeout=900); print((_o.stdout+_o.stderr)[-700:])
    except Exception as e: print('descent plan failed:',e)
if os.path.exists(S+'roundkick'):      # 31 Dec: notebooks of the round that run their records with the BASE KICK (engine vkb.cpp: a few shared values replaced and banned for the run, then the usual cooling). File content: NOTEBOOKS KICKS, e.g. "1,3 3". Kick runs are half as long and twice as many (a 300 s run on the Mac found 0346 156 -> 155 -> 153). A notebook that already has its own plan (descent) is left alone; any failure leaves the normal plan.
    try:
        _w=open(S+'roundkick').read().split(); _kk=_w[1] if len(_w)>1 else '3'; _b=json.load(open(S+'plan_r%s.json'%N))
        for _q in [int(x) for x in _w[0].split(',')]:
            _f=S+'plan_r%s_%d.json'%(N,_q)
            if os.path.exists(_f): print('kick plan: notebook',_q,'already has its own plan'); continue
            _l=_b['order'][_q-1]; json.dump(dict(_b,order=[_l+_l],runs=2*int(_b.get('runs',8)),eng='vkb',opt=dict(_b.get('opt',{}),VSA_KICK=_kk,VSA_KD='2',VSA_ED='2',VSA_KB='1')),open(_f,'w')); print('kick plan: round',N,'notebook',_q,'kicks',_kk,'runs',2*len(_l),'half length')
    except Exception as e: print('kick plan failed:',e)

if os.path.exists(S+'roundswap'):      # 2 Jan: PAIRED ENGINE TEST, costs no record hunting. File content (json): {"new":1,"old":2,"eng":"me3","opt":{"VSA_PM":"25",...}}: the records of both notebooks run ONCE with the new engine (notebook new) and once with the usual one (notebook old)
    try:
        _w=json.load(open(S+'roundswap')); _b=json.load(open(S+'plan_r%s.json'%N)); _l=list(dict.fromkeys(_b['order'][_w['new']-1]+_b['order'][_w['old']-1]))
        for _q,_x in ((_w['new'],dict(eng=_w['eng'],opt=dict(_b.get('opt',{}),**_w['opt']))),(_w['old'],{})): json.dump(dict(_b,order=[_l],**_x),open(S+'plan_r%s_%d.json'%(N,_q),'w'))
        json.dump({'round':N,'ids':_l,**_w},open(S+'swaptest_r%s.json'%N,'w')); print('engine pair: round',N,'notebook',_w['new'],_w['eng'],'against notebook',_w['old'],'on',len(_l),'records')
    except Exception as e: print('engine pair plan failed:',e)

if MODE=='short':      # 2 Jan 04:00: the descent notebook too (12 of its 17 shortenings came in the first 40 % of the run): 80 short runs instead of 32
    for _q in '1234':
        _f=S+'plan_r%s_%s.json'%(N,_q)
        try:
            _p=json.load(open(_f))
            if _p.get('starts') and _p.get('runs')!=20: _o=_p['order'][0]; _p.update(runs=20,opt=dict(_p['opt'],VSA_STRETCH='2.5'),order=[(_o*3)[:80]]); json.dump(_p,open(_f,'w')); print('notebook',_q,'descent in short runs:',len(_p['order'][0]))
        except FileNotFoundError: pass
        except Exception as e: print('short descent plan failed:',e)
