"""rel2.py : is a large target a multiple of another target (plus or minus small numbers)?  Ti = (Tj + c2) * q + c1, |c2| <= 256, |c1| <= 1024.
A hit counts only when chance would give it with probability under 1 in 1000 over the whole puzzle. Control: the same scan on random numbers of the same sizes."""
import sys,json,random,collections
sys.path.insert(0,'.')
from run_vsa import P,rd
from lns import derive
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
B=rd(S+'live/best.csv'); b=json.load(open(S+'live/bound.json'))
def scan(T,Tb):
    """T: candidate inner targets, Tb: outer numbers. returns list of (outer index, inner, c2, q, c1)"""
    H=[]; npair=len(T)*len(Tb)
    for oi,x in enumerate(Tb):
        for y in T:
            if y.bit_length()<22 or x.bit_length()<y.bit_length()+3: continue
            if npair*513*2050/(y-256)>1e-3: continue          # chance of any hit in this puzzle at this size must be small
            for c2 in range(-256,257):
                m=y+c2; r=x%m
                if r>m-r: r-=m
                if -1024<=r<=1024: H.append((oi,y,c2,(x-r)//m,r)); break
    return H
random.seed(11); tot=ctl=0; used=unused=0; rows=[]
ids=[k for k in sorted(b)]
for k in ids:
    p=P[k]; T=sorted(set(p.targets)); h=scan(T,T)
    R=[random.randrange(1<<(t.bit_length()-1),1<<t.bit_length()) for t in T]; ctl+=len(scan(T,R))
    if not h: continue
    tot+=len(h); order,par=derive(p,B[k]); S0=set(p.starts)
    def anc(z,seen):
        for u in par.get(z,()):
            if u not in seen: seen.add(u); anc(u,seen)
        return seen
    for oi,y,c2,q,c1 in h:
        x=T[oi]; a=anc(x,set()); u=y in a
        used+=u; unused+=not u
        cone=sum(1 for z in a if z not in S0)
        rows.append((k[-4:],x.bit_length(),y.bit_length(),c2,q,c1,u,(y+c2) in a or (y+c2)==y))
print('puzzles',len(ids),'hits',tot,'control hits',ctl,'| record builds the big target from the small one:',used,'does not:',unused)
c=collections.Counter(r[0] for r in rows if not r[6]); print('puzzles with unused relations',len(c),'top',c.most_common(12))
for r in [r for r in rows if not r[6]][:25]: print(r)
json.dump(rows,open(S+'rel2.json','w'))
