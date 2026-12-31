"""poolband.py : the reheat pool (eq39 mix30 mix40) by record length band and runs already spent at the current record length."""
import sys,json,re,collections,glob
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; B=rd(S+'live/best.csv'); R=json.load(open(S+'resid.json'))
def cls(k):
    p=P[k]; b=[t.bit_length() for t in p.targets]; m=sum(b)/len(b)
    if R[k][1]: return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix%d'%(10*int(m//10))
same=collections.Counter()
for l in open(S+'farm/farm.log',errors='replace'):
    m=re.match(r'\d\d:\d\d run (scored_\d+) (\d+) end [+-]\d+ \[([^\]]*)\]',l)
    if not m or any(x in m.group(3) for x in ('lns','st1','st2','feed')): continue
    k=m.group(1)
    if k in B and int(m.group(2))==len(B[k]): same[k]+=1
seen=set()
for f in glob.glob(S+'r[0-9]*logs/s*.txt')+glob.glob(S+'live/logs/s[1-8].txt'):
    for m in re.finditer(r'runf? (scored_\d+) (\d+) .*?wall (\d+)',open(f,errors='replace').read()):
        if m.group(0) in seen: continue
        seen.add(m.group(0)); k=m.group(1)
        if k in B and int(m.group(2))==len(B[k]): same[k]+=1
T=collections.defaultdict(collections.Counter)
for k in B:
    if cls(k) in ('eq39','mix30','mix40') and 100<=len(B[k])<=230:
        n=same[k]; T[len(B[k])//20*20]['0' if n==0 else '1-2' if n<3 else '3-5' if n<6 else '6+']+=1
for b in sorted(T): print('length %3d-%3d:'%(b,b+19),' '.join('%s runs: %3d'%(x,T[b][x]) for x in ('0','1-2','3-5','6+')),'| records',sum(T[b].values()))
