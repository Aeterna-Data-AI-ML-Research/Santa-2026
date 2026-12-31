"""qband.py : the bench queue by batch/arm, record length band and runs already spent at the current record length."""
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
for f in glob.glob(S+'r[0-9]*logs/s*.txt'):
    for m in re.finditer(r'\brunf? (scored_\d+) (\d+) [^\n]*?wall (\d+)',open(f,errors='replace').read()):
        k=m.group(1)
        if k in B and int(m.group(2))==len(B[k]): same[k]+=1
T=collections.defaultdict(collections.Counter); pos=collections.defaultdict(list)
for i,l in enumerate(open(S+'farm/queue.txt')):
    if not l.strip(): continue
    k='scored_'+l.split()[0]; a=(re.search(r'bench=(\w+)',l) or [0,'-'])[1]+'/'+(re.search(r'arm=(\w+)',l) or [0,'-'])[1]
    L=len(B[k]); n=same[k]; pos[a].append(i)
    T[a][('<120' if L<120 else '120-139' if L<140 else '140-159' if L<160 else '160+')+(' worn' if n>=6 else '')]+=1; T[a]['class '+cls(k)]+=1
for a in sorted(T): print(a,'queue lines',min(pos[a]),'-',max(pos[a]),'|',' ; '.join('%s: %d'%x for x in sorted(T[a].items())))
