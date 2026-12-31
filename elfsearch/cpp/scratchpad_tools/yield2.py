"""yield2.py : win rate of record-start runs in farm.log by class, by 'our engine won on this puzzle before' and by earlier tries (to choose pools for Kaggle rounds)."""
import sys,json,re,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; R=json.load(open(S+'resid.json'))
def cls(k):
    p=P[k]; b=[t.bit_length() for t in p.targets]; m=sum(b)/len(b)
    if R[k][1]: return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix%d'%(10*int(m//10))
won=collections.defaultdict(list)   # puzzle -> run indexes at which a win happened
runs=[]
for l in open(S+'farm/farm.log',errors='replace'):
    m=re.match(r'(\d\d:\d\d) run (scored_\d+) (\d+) end ([+-]\d+) \[([^\]]*)\].*wall (\d+)',l)
    if not m: continue
    o=m.group(5)
    if 'lns' in o or 'st1' in o or 'st2' in o or 'feed' in o: continue
    if 'rec=1' not in o and 'reheat' not in o and 'hi=0.68' not in o: continue
    runs.append((m.group(2),int(m.group(4)),int(m.group(6)),o))
print('record-start runs in the log:',len(runs))
seen=collections.Counter(); wonb=set(); T=collections.defaultdict(lambda:[0,0,0,0.0])
for k,e,w,o in runs:
    c=cls(k); key=(c,'won before' if k in wonb else 'never won',min(seen[k],3))
    for kk in (key,(c,key[1],'all'),(c,'any','all'),('ALL',key[1],'all')):
        t=T[kk]; t[0]+=1; t[3]+=w/3600.
        if e<0: t[1]+=1; t[2]-=e
    seen[k]+=1
    if e<0: wonb.add(k)
for kk in sorted(T,key=str):
    t=T[kk]
    if kk[2]=='all' and t[0]>=20: print('%-6s %-11s runs %5d wins %4d (%4.1f%%) steps %4d  per 100 CPU h %5.1f'%(kk[0],kk[1],t[0],t[1],100.*t[1]/t[0],t[2],100*t[2]/max(t[3],1e-9)))
print('by earlier tries (classes eq39 mix30 mix40):')
for st in ('never won','won before'):
    for n in range(4):
        a=[T[(c,st,n)] for c in ('eq39','mix30','mix40') if (c,st,n) in T]
        r=sum(x[0] for x in a); w=sum(x[1] for x in a); s=sum(x[2] for x in a); h=sum(x[3] for x in a)
        if r: print('  %-11s tries %s%s runs %5d wins %4d (%4.1f%%) per 100 CPU h %5.1f'%(st,n,'+' if n==3 else ' ',r,w,100.*w/r,100*s/max(h,1e-9)))
