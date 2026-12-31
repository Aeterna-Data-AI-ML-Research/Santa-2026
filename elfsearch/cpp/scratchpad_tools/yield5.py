"""yield5.py : home record-start runs (farm.log): win rate by record length band and by runs already spent at the same record length."""
import sys,json,re,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; R=json.load(open(S+'resid.json'))
def cls(k):
    p=P[k]; b=[t.bit_length() for t in p.targets]; m=sum(b)/len(b)
    if R[k][1]: return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix%d'%(10*int(m//10))
C=('eq39','mix30','mix40'); T=collections.defaultdict(lambda:[0,0,0,0.0]); seen=collections.Counter()
for l in open(S+'farm/farm.log',errors='replace'):
    m=re.match(r'(\d\d:\d\d) run (scored_\d+) (\d+) end ([+-]\d+) \[([^\]]*)\].*wall (\d+)',l)
    if not m: continue
    o=m.group(5)
    if 'lns' in o or 'st1' in o or 'st2' in o or 'feed' in o: continue
    if 'rec=1' not in o and 'reheat' not in o and 'hi=0.68' not in o: continue
    k=m.group(2); b=int(m.group(3)); e=int(m.group(4)); w=int(m.group(6))
    if cls(k) not in C: continue
    n=seen[(k,b)]; seen[(k,b)]+=1; nb='0-2' if n<3 else '3-5' if n<6 else '6-9' if n<10 else '10+'
    bd='100-139' if b<140 else '140-159' if b<160 else '160+'
    for kk in ((bd,nb),('ALL',nb)):
        t=T[kk]; t[0]+=1; t[3]+=w/3600.
        if e<0: t[1]+=1; t[2]-=e
for bd in ('100-139','140-159','160+','ALL'):
    for nb in ('0-2','3-5','6-9','10+'):
        t=T[(bd,nb)]
        if t[0]: print('length %-8s earlier runs at this length %-4s runs %4d wins %3d (%4.1f%%) per 100 CPU h %5.1f'%(bd,nb,t[0],t[1],100.*t[1]/t[0],100*t[2]/max(t[3],1e-9)))
