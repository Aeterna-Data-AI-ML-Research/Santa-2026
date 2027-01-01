"""gaphist.py : plain record-start runs of the bench on puzzles that were on the gap map (a published length below ours), by class, against the class as a whole"""
import re,json,collections,glob
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
import sys; sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import P
R=json.load(open(S+'resid.json')); G=json.load(open(S+'live/gap30.json'))
def cls(k):
    p=P[k]; b=[t.bit_length() for t in p.targets]; m=sum(b)/len(b)
    if R[k][1]: return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix%d'%(10*int(m//10))
g=collections.defaultdict(lambda:[0,0]); al=collections.defaultdict(lambda:[0,0]); on=collections.defaultdict(lambda:[0,0])
for l in open(S+'farm/farm.log',errors='replace'):
    m=re.match(r'\S+ run (scored_\d+) (\d+) end ([+-]\d+) \[(.*?)\]',l)
    if not m or 'feed=' in m[4] or 'hi=0.68' not in m[4]: continue
    k=m[1]; w=int(m[3])<0; c=cls(k); al[c][0]+=1; al[c][1]+=w
    if 'bench=gap' in m[4]: g[c][0]+=1; g[c][1]+=w
    if k in G: on[c][0]+=1; on[c][1]+=w
for c in sorted(al): print('%-6s all plain runs %4d wins %3d | bench=gap %3d wins %d | puzzles on today\'s gap map %3d wins %d'%(c,*al[c],*g[c],*on[c]))
