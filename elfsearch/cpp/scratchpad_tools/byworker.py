"""byworker.py : win rate of standard record-start reheats in farm.log by worker (machines differ 3.5x in speed: a natural run-length experiment)."""
import sys,json,re,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; R=json.load(open(S+'resid.json'))
def cls(k):
    p=P[k]; b=[t.bit_length() for t in p.targets]; m=sum(b)/len(b)
    if R[k][1]: return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix%d'%(10*int(m//10))
day=0; prev=''; rows=[]; aws=[None,None]
for l in open(S+'farm/farm.log',errors='replace'):
    t=l[:5]
    if re.match(r'\d\d:\d\d',t):
        if t<prev and prev[:2]>='20' and t[:2]<='03': day+=1
        prev=t
    m=re.match(r'(\d\d:\d\d) run (scored_\d+) (\d+) end ([+-]\d+) \[([^\]]*)\].*wall (\d+).*@(\S+)',l)
    if not m: continue
    o=m.group(5); w=m.group(7); wall=int(m.group(6))
    if 'aws' in w:
        if aws[0] is None: aws[0]=len(rows)
        aws[1]=len(rows)
    if 'lns' in o or 'st1' in o or 'st2' in o or 'feed' in o or 'env=' in o: continue
    if 'hi=0.68' not in o or 'up=.0375' not in o or not 2000<=wall<=2500: continue
    if 'rec=1' not in o and 'reheat' not in o: continue
    rows.append((day,m.group(1),m.group(2),int(m.group(3)),int(m.group(4)),wall,w,o))
print('standard record-start reheats:',len(rows),'days',day+1,'aws rows',aws)
def tab(sel,title):
    T=collections.defaultdict(lambda:[0,0,0,0.0])
    for d,t,k,b,e,wall,w,o in sel:
        n='aws' if 'aws' in w else 'win' if 'win' in w else 'mac2' if 'mzs' in w else 'thismac'
        for kk in (n,'ALL'):
            x=T[kk]; x[0]+=1; x[3]+=wall/3600.
            if e<0: x[1]+=1; x[2]-=e
    print(title)
    for n in sorted(T):
        x=T[n]; print('  %-8s runs %5d wins %4d (%4.1f%%) steps %4d per 100 CPU h %5.1f'%(n,x[0],x[1],100.*x[1]/x[0],x[2],100*x[2]/x[3]))
C=('eq39','mix30','mix40')
tab(rows,'all classes, all time')
tab([r for r in rows if cls(r[2]) in C],'eq39+mix30+mix40, all time')
if aws[0] is not None:
    tab([r for i,r in enumerate(rows) if aws[0]<=i<=aws[1] and cls(r[2]) in C],'eq39+mix30+mix40, while AWS was on')
    tab([r for i,r in enumerate(rows) if i>aws[1] and cls(r[2]) in C],'eq39+mix30+mix40, after AWS')
for a in sorted(set(re.search(r'bench=(\w+)',r[7]).group(1) if 'bench=' in r[7] else '-' for r in rows)):
    s=[r for r in rows if ('bench='+a+' ' in r[7]+' ') or (a=='-' and 'bench=' not in r[7])]
    if len(s)>=30: tab(s,'batch '+a)
print('end minus record, standard reheats at home, by worker:')
D=collections.defaultdict(collections.Counter)
for d,t,k,b,e,wall,w,o in rows:
    n='win' if 'win' in w else 'mac2' if 'mzs' in w else 'thismac'; D[n][max(-1,min(e,3))]+=1; D['ALL'][max(-1,min(e,3))]+=1
for n in sorted(D):
    tot=sum(D[n].values()); print('  %-8s'%n,' '.join('%+d:%4.1f%%'%(x,100.*D[n][x]/tot) for x in sorted(D[n])),'n',tot)
import glob
ids=set()
for f in glob.glob(S+'r32logs/s*.txt'):
    ids|=set(re.findall(r'run (scored_\d+) ',open(f,errors='replace').read()))
c=collections.Counter(cls(k) for k in ids); print('round 32/32b classes',dict(c))
L=collections.Counter((P[k].limit if hasattr(P[k],'limit') else 0) for k in ids)
hb=collections.Counter(r[3]//40*40 for r in rows); print('home standard reheats by record length band',dict(sorted(hb.items())))
