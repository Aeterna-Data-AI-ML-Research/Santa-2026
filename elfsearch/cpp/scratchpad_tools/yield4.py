"""yield4.py : win rate of record-start runs by record length band (home farm.log and Kaggle round logs), classes eq39 mix30 mix40."""
import sys,json,re,collections,glob
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; R=json.load(open(S+'resid.json'))
def cls(k):
    p=P[k]; b=[t.bit_length() for t in p.targets]; m=sum(b)/len(b)
    if R[k][1]: return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix%d'%(10*int(m//10))
C=('eq39','mix30','mix40')
def band(b): return 80 if b<100 else 100 if b<120 else 120 if b<140 else 140 if b<160 else 160 if b<180 else 180
T=collections.defaultdict(lambda:[0,0,0,0.0]); seen=collections.Counter()
for l in open(S+'farm/farm.log',errors='replace'):
    m=re.match(r'(\d\d:\d\d) run (scored_\d+) (\d+) end ([+-]\d+) \[([^\]]*)\].*wall (\d+)',l)
    if not m: continue
    o=m.group(5)
    if 'lns' in o or 'st1' in o or 'st2' in o or 'feed' in o: continue
    if 'rec=1' not in o and 'reheat' not in o and 'hi=0.68' not in o: continue
    k=m.group(2); b=int(m.group(3)); e=int(m.group(4)); w=int(m.group(6))
    if cls(k) not in C: continue
    n=seen[(k,b)]; seen[(k,b)]+=1
    for kk in (('home',band(b),'all'),('home',band(b),'first 3' if n<3 else 'later'),('home','ALL','all')):
        t=T[kk]; t[0]+=1; t[3]+=w/3600.
        if e<0: t[1]+=1; t[2]-=e
for f in sorted(glob.glob(S+'r[0-9]*logs/s*.txt')):
    rn=int(re.search(r'r(\d+)logs',f).group(1))
    if rn<21: continue
    for m in re.finditer(r'run (scored_\d+) (\d+) slow single up (\S+) \d+ \d+ start (\d+) unit \d+ ms \d+ hi (\S+) lengths \[\d+\] min (\d+)(?: ev \d+)? wall (\d+)',open(f,errors='replace').read()):
        k=m.group(1); b=int(m.group(2)); e=int(m.group(6))-b; w=int(m.group(7))
        if int(m.group(4))!=b or cls(k) not in C: continue
        for kk in (('kaggle',band(b),'all'),('kaggle','ALL','all'),('kaggle r%d'%rn,'ALL','all')):
            t=T[kk]; t[0]+=1; t[3]+=4*w/3600./4
            if e<0: t[1]+=1; t[2]-=e
for kk in sorted(T,key=str):
    t=T[kk]
    if t[0]>=10: print('%-10s length %-4s %-8s runs %5d wins %4d (%4.1f%%) steps %4d  per 100 CPU h %5.1f'%(kk[0],kk[1],kk[2],t[0],t[1],100.*t[1]/t[0],t[2],100*t[2]/max(t[3],1e-9)))
