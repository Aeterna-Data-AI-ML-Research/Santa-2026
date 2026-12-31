"""mklen2.py : bench batch 'len2' = the paired run-length test on UNWORN productive records (140+ steps, under 6 record-start runs at the current length,
where standard runs win 3-8 % at home): per puzzle one run of 6600 s (arm U3) and three runs of 2200 s (arm U1), equal CPU time per arm.
Lines go behind batch len (worn records) and in front of the older batches. Counts include saved Kaggle runs (the mklen.py count missed them)."""
import sys,os,json,re,glob,collections,random
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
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
saved=collections.Counter(); live=collections.Counter()
for f in glob.glob(S+'r[0-9]*logs/s*.txt')+glob.glob(S+'live/logs/s[1-8].txt'):
    for m in re.finditer(r'\brunf? (scored_\d+) (\d+) [^\n]*?wall (\d+)',open(f,errors='replace').read()): (live if '/live/' in f else saved)[m.group(0)]+=1
for txt,n in list(saved.items())+[(x,n) for x,n in live.items() if x not in saved]:
    k,b=txt.split()[1:3]
    if k in B and int(b)==len(B[k]): same[k]+=n
p=S+'farm/queue.txt'; q=[l for l in open(p).read().split('\n') if l.strip()]
busy={'scored_'+l.split()[0] for l in q}
pick=[k for k in sorted(B) if k not in busy and cls(k) in ('eq39','mix30','mix40') and 140<=len(B[k])<=230 and same[k]<6]
print('unworn records of 140+ steps:',len(pick),'| lengths',sorted(collections.Counter(len(B[k])//20*20 for k in pick).items()),'| classes',sorted(collections.Counter(cls(k) for k in pick).items()),'| runs at this length',sorted(collections.Counter(same[k] for k in pick).items()))
if '--go' not in sys.argv: sys.exit()
opt='a40=99 a60=99 hi=0.68 lo=0.25 up=.0375 bench=len2 arm=%s eng=el1 rec=1'; new=[]
random.seed(3013); random.shuffle(pick)
for k in pick:
    new.append('%s 6600 '%k[-4:]+opt%'U3'); new+=['%s 2200 '%k[-4:]+opt%'U1']*3
q=[l for l in open(p).read().split('\n') if l.strip()]   # re-read: the job server pops lines all the time
i=max([j for j,l in enumerate(q) if 'bench=len ' in l or 'bench=pf1' in l or 'bench=f1' in l or 'bench=gap' in l]+[-1])+1
out=q[:i]+new+q[i:]; open(p+'.tmp','w').write('\n'.join(out)+'\n'); os.replace(p+'.tmp',p)
print('queue: %d lines before, %d now; len2 lines %d placed at line %d'%(len(q),len(out),len(new),i))
