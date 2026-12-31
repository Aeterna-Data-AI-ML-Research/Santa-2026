"""mklen.py [NPUZ] : bench batch 'len' = paired run-length test on WORN records (6 or more record-start runs at the current length, where standard runs won 0 of 41):
per puzzle one run of 6600 s (arm L3) and three runs of 2200 s (arm L1), equal CPU time per arm. Puts the lines behind the public-fresh lines and removes the rest of batch m20
(mixed 20-29-bit class: 0 wins in 62 runs)."""
import sys,os,json,re,glob,collections,random
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; NP=int(sys.argv[1]) if len(sys.argv)>1 else 40
B=rd(S+'live/best.csv'); R=json.load(open(S+'resid.json'))
def cls(k):
    p=P[k]; b=[t.bit_length() for t in p.targets]; m=sum(b)/len(b)
    if R[k][1]: return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix%d'%(10*int(m//10))
same=collections.Counter()
for l in open(S+'farm/farm.log',errors='replace'):
    m=re.match(r'\d\d:\d\d run (scored_\d+) (\d+) end [+-]\d+ \[([^\]]*)\]',l)
    if not m or any(x in m.group(3) for x in ('lns','st1','st2','feed')): continue
    if m.group(1) in B and int(m.group(2))==len(B[m.group(1)]): same[m.group(1)]+=1
seen=set()
for f in glob.glob(S+'r[0-9]*logs/s*.txt')+glob.glob(S+'live/logs/s[1-8].txt'):
    for m in re.finditer(r'^runf? (scored_\d+) (\d+) .*wall (\d+)',open(f,errors='replace').read(),re.M):
        if m.group(0) in seen: continue
        seen.add(m.group(0))
        if m.group(1) in B and int(m.group(2))==len(B[m.group(1)]): same[m.group(1)]+=1
p=S+'farm/queue.txt'; q=[l for l in open(p).read().split('\n') if l.strip()]
busy={'scored_'+l.split()[0] for l in q if 'bench=m20' not in l}
for f in glob.glob(S+'plan_r32*.json'):
    for o in json.load(open(f)).get('order',[]): busy.update(o if isinstance(o,list) else [o])
worn=[k for k in sorted(B) if k not in busy and cls(k) in ('eq39','mix30','mix40') and 100<=len(B[k])<=230 and same[k]>=6]
random.seed(3012); random.shuffle(worn); pick=worn[:NP]
print('worn records available',len(worn),'picked',len(pick),'classes',sorted(collections.Counter(cls(k) for k in pick).items()),'tries',sorted(collections.Counter(same[k] for k in pick).items()))
opt='a40=99 a60=99 hi=0.68 lo=0.25 up=.0375 bench=len arm=%s eng=el1 rec=1'
new=[]
for k in pick:
    new.append('%s 6600 '%k[-4:]+opt%'L3'); new+=['%s 2200 '%k[-4:]+opt%'L1']*3
front=[l for l in q if 'bench=pf1' in l or 'bench=f1' in l or 'bench=gap' in l]; rest=[l for l in q if l not in front and 'bench=m20' not in l]
out=front+new+rest; open(p+'.tmp','w').write('\n'.join(out)+'\n'); os.replace(p+'.tmp',p)
print('queue: %d lines before, %d now (front %d, len %d, rest %d; %d m20 lines removed)'%(len(q),len(out),len(front),len(new),len(rest),sum('bench=m20' in l for l in q)))
