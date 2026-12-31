"""tried.py : for every class, how many live records have had 0 / 1-2 / 3-5 / 6+ record-start runs at their CURRENT length (farm.log + saved Kaggle logs), and their steps."""
import sys,json,re,glob,collections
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
    if m.group(1) in B and int(m.group(2))==len(B[m.group(1)]): same[m.group(1)]+=1
seen=set()
for f in glob.glob(S+'r[0-9]*logs/s*.txt')+glob.glob(S+'live/logs/s[1-8].txt'):
    for m in re.finditer(r'^runf? (scored_\d+) (\d+) .*wall (\d+)',open(f,errors='replace').read(),re.M):
        if m.group(0) in seen: continue
        seen.add(m.group(0))
        if m.group(1) in B and int(m.group(2))==len(B[m.group(1)]): same[m.group(1)]+=1
T=collections.defaultdict(lambda:collections.Counter()); LN=collections.defaultdict(list)
bk=lambda n:'0' if n==0 else '1-2' if n<3 else '3-5' if n<6 else '6+'
for k in B:
    c=cls(k); band='<100' if len(B[k])<100 else '100-230' if len(B[k])<=230 else '>230'
    T[(c,band)][bk(same[k])]+=1; LN[(c,band)].append(len(B[k]))
print('%-6s %-8s %5s %5s %5s %5s %5s   steps'%('class','length','n','0','1-2','3-5','6+'))
for key in sorted(T):
    t=T[key]; print('%-6s %-8s %5d %5d %5d %5d %5d   %d'%(key[0],key[1],sum(t.values()),t['0'],t['1-2'],t['3-5'],t['6+'],sum(LN[key])))
if len(sys.argv)>1: print([k for k in sorted(B) if cls(k) in sys.argv[1].split(',') and same[k]==0][:60])
