"""mkkb.py [--go] [n=30] [secs=600] [seeds=2] [arms=2,4] [mode=worn|soft] : bench batch kb = BASE KICK from the live record (engine kb1 = el1 + base kick, 31 Dec).
A kick replaces KICK shared values (two or more targets on them) by plans that may cost up to 2 values more and bans them for the run; the run then cools
0.68 -> 0.25 as usual. Local test: 60 s runs end +2..+7 with half of the values changed; a 300 s run on 0346 found 156 -> 155 and another ended level with a third
of the values kept. Every line starts from the live record (rec=1), so a shorter set is a real win and goes the normal way; an end state at record length is kept
in farm/ends0.jsonl (kbharvest.py turns the far ones into equal-length starts). mode=worn: the records with the most record-start runs and no win today.
Lines are interleaved one-to-one with the front of the queue."""
import sys,json,re,os,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; R=json.load(open(S+'resid.json')); B=rd(S+'live/best.csv')
X=dict(a.split('=') for a in sys.argv[1:] if '=' in a); N=int(X.get('n',30)); SECS=int(X.get('secs',600)); SEEDS=int(X.get('seeds',2)); ARMS=X.get('arms','2,4').split(',')
def cls(k):
    p=P[k]; b=[t.bit_length() for t in p.targets]; m=sum(b)/len(b)
    if R[k][1]: return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix%d'%(10*int(m//10))
runs=collections.Counter(); won=set(); last={}
for l in open(S+'farm/farm.log',errors='replace'):
    if ' run ' in l[:12] and 'rec=1' in l and ' WEAK' not in l: runs[l.split()[2]]+=1
    if ' fit ' in l[:12] and ' WIN ' in l: last[l.split()[2]]=l[:5]
ok=[k for k in B if cls(k) in ('eq39','mix30','mix40') and 120<=len(B[k])<=200 and k not in last]
ok.sort(key=lambda k:-runs[k]); pick=[]; per=collections.Counter()
for k in ok:
    if per[cls(k)]>=N//3+1: continue
    pick.append(k); per[cls(k)]+=1
    if len(pick)>=N: break
print('puzzles',len(pick),dict(per),'| record-start bench runs on them so far: %d (min %d, max %d), wins on the bench: 0'%(sum(runs[k] for k in pick),min(runs[k] for k in pick),max(runs[k] for k in pick)))
lines=[]
for s in range(SEEDS):
    for k in pick:
        for a in ARMS: lines.append('%s %d a40=99 a60=99 hi=0.68 lo=0.25 up=.0375 rec=1 bench=kb arm=k%s eng=kb1 env=VSA_KICK:%s+VSA_KD:2+VSA_ED:2+VSA_KB:1'%(k[-4:],SECS,a,a))
print('lines',len(lines),'| CPU hours %.1f'%(len(lines)*SECS/3600)); print(lines[0])
if '--go' in sys.argv:
    p=S+'farm/queue.txt'; q=[l for l in open(p).read().split('\n') if l.strip()]; out=[]; i=0
    for j,l in enumerate(lines):
        out.append(l)
        if i<len(q): out.append(q[i]); i+=1
    out+=q[i:]; assert len(out)==len(q)+len(lines)
    open(p+'.tmp','w').write('\n'.join(out)+'\n'); os.replace(p+'.tmp',p); json.dump(pick,open(S+'kb_pick.json','w')); print('queued, queue now',len(out),'lines')
