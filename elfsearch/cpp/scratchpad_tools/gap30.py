"""gap30.py : published per-puzzle LENGTH tables (no programs) against our live records: where a shorter program provably exists. Tables are read as data only. Writes live/gap30.json = {id: [our length, shortest published, source]}."""
import sys,csv,glob,json,os,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
B={k:len(v) for k,v in rd(S+'live/best.csv').items()}; R=json.load(open(S+'resid.json'))
def cls(k):
    p=P[k]; b=[t.bit_length() for t in p.targets]; m=sum(b)/len(b)
    if R[k][1]: return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix%d'%(10*int(m//10))
best={}; 
for f in sorted(glob.glob(S+'len30/*/*.csv')):
    src=f.split('/')[-2].split('_')[0]; rows=list(csv.reader(open(f)))
    if not rows or len(rows)<900: continue
    t={}
    for r in rows:
        if len(r)<2 or not r[0].startswith('scored_'): continue
        try: t[r[0]]=int(float(r[1]))
        except ValueError: pass
    if len(t)<990 or min(t.values())<1: print('skip',f[len(S):],len(t)); continue
    tot=sum(t.values())
    if not 100000<tot<140000: print('skip (not a length table)',f[len(S):],tot); continue
    below=[k for k in t if k in B and t[k]<B[k]]
    print('%-18s total %d | shorter than ours on %d puzzles, %d steps'%(src,tot,len(below),sum(B[k]-t[k] for k in below)))
    for k in below:
        if k not in best or t[k]<best[k][0]: best[k]=(t[k],src)
g={k:[B[k],v[0],v[1]] for k,v in best.items()}
for k in sorted(g): print(k[-4:],cls(k),'ours',g[k][0],'theirs',g[k][1],g[k][2])
json.dump(g,open(S+'live/gap30.json','w'))
c=collections.Counter(cls(k) for k in g); s=collections.Counter()
for k in g: s[cls(k)]+=g[k][0]-g[k][1]
print('proven gaps: %d puzzles, %d steps'%(len(g),sum(a-b for a,b,_ in g.values())))
print('by class (puzzles/steps):',' '.join('%s %d/%d'%(x,c[x],s[x]) for x in sorted(c)))
print('by gap size:',sorted(collections.Counter(a-b for a,b,_ in g.values()).items()))
