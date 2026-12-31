"""kickclue.py : what should a kick remove? For the 13 exact win pairs (essence3.json: start file A -> essential change, O = values out, I = values in):
how many independent ROOTS does the out-set have (values of O with no parent in O), what do roots look like against the other shared helpers of A
(targets served, direct users, bits, depth), and how likely is a random kick of n shared values to hit one."""
import sys,json,statistics,collections
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
sys.path.insert(0,S); sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from region import derive
E=json.load(open(S+'essence3.json')); rows=[]; feat=collections.defaultdict(list); pct=collections.defaultdict(list)
for e in E:
    k,fd=e[0],e[1]; X=e[-1]; O=set(X['O']); t=open(S+'farm/feeds/'+fd+'.txt').read().split(); L=int(t[1]); ns=int(t[2]); st=set(int(x) for x in t[3:3+ns]); nt=int(t[3+ns]); tg=set(int(x) for x in t[4+ns:4+ns+nt]); nv=int(t[4+ns+nt]); A=set(int(x) for x in t[5+ns+nt:5+ns+nt+nv])
    PR=derive(A,st,L)[0]
    if PR is None: print(k,'start not derivable'); continue
    anc={}
    def an(v):
        if v in st: return frozenset()
        if v not in anc: a,b=PR[v]; anc[v]=frozenset({v})|an(a)|an(b)
        return anc[v]
    dep=collections.Counter(); 
    for g in tg:
        for v in an(g): dep[v]+=1
    use=collections.Counter()
    for v,(a,b) in PR.items(): use[a]+=1; use[b]+=1
    depth={}
    def dp(v):
        if v in st: return 0
        if v not in depth: depth[v]=1+max(dp(PR[v][0]),dp(PR[v][1]))
        return depth[v]
    H=[v for v in A if v not in st and v not in tg]; SH=[v for v in H if dep[v]>=2]; O=O&set(PR)
    roots=[v for v in O if PR[v][0] not in O and PR[v][1] not in O]; rsh=[v for v in roots if dep[v]>=2 and v not in tg]
    # smallest set of roots whose descendants (within A) cover all of O
    desc=lambda r:{v for v in O if r in an(v)}
    need=set(O); cover=[]
    while need:
        r=max(roots,key=lambda r:len(desc(r)&need)); c=desc(r)&need
        if not c: break
        cover.append(r); need-=c
    rows.append((k,len(H),len(SH),len(O),len(roots),len(rsh),len(cover),sum(1 for v in O if v in tg)))
    for name,f in (('targets',lambda v:dep[v]),('users',lambda v:use[v]),('bits',lambda v:v.bit_length()),('depth',dp)):
        base=sorted(f(v) for v in SH)
        for v in rsh: feat[name].append(f(v)); pct[name].append(sum(1 for x in base if x<f(v))/max(1,len(base)))
        feat[name+'_all']+=base
print('puzzle  helpers shared | out  roots  shared roots  roots that cover the out-set  targets in out')
for r in rows: print('%s   %4d  %4d | %3d  %4d   %4d   %4d   %4d'%((r[0][-4:],)+r[1:]))
md=lambda i:statistics.median(r[i] for r in rows); print('median: shared helpers %s, out %s, roots %s, shared roots %s'%(md(2),md(3),md(4),md(5)))
print('shared ROOTS of the change against all shared helpers of the start:')
for n in ('targets','users','bits','depth'):
    a,b=feat[n],feat[n+'_all']; q=lambda x,p:sorted(x)[int(p*(len(x)-1))]
    print('  %-8s roots: quartiles %s / %s / %s   all shared: %s / %s / %s   | mean rank of a root among shared helpers %.0f%%'%(n,q(a,.25),q(a,.5),q(a,.75),q(b,.25),q(b,.5),q(b,.75),100*statistics.mean(pct[n])))
