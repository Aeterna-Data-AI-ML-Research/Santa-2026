"""seedrank_lib.py : score(A,st,tg,L) -> {candidate seed: (one-step uses, of them targets)}; taken from seedrank.py."""
import sys,collections
sys.path.insert(0,'/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/')
from region import derive
def score(A,st,tg,L):
    D=sorted(set(A)|set(st)); Ds=set(D); PR=derive(set(A),set(st),L)[0]; anc={}
    def an(v):
        if v in st: return frozenset([v])
        if v not in anc: a,b=PR[v]; anc[v]=frozenset([v])|an(a)|an(b)
        return anc[v]
    cand=collections.defaultdict(list)
    for i,a in enumerate(D):
        for b in D[i:]:
            for c in (a+b,b-a,a*b,(b//a if b%a==0 else 0)):
                if 1<c<=L and c not in Ds and len(cand[c])<3: cand[c].append((a,b))
    links=collections.defaultdict(list); X=[x for x in D if x not in st]
    for x in X:
        for y in D:
            if y==x: continue
            for c in (x-y,x+y,y-x,(x//y if x%y==0 else 0),x*y,(y//x if y%x==0 else 0)):
                if c in cand: links[c].append((x,y))
    U={}
    for c,ab in cand.items():
        best=(0,0)
        for a,b in ab:
            bad=an(a)|an(b); xs={x for x,y in links[c] if x not in bad and x not in an(y)}
            best=max(best,(len(xs),sum(1 for x in xs if x in tg)))
        U[c]=best
    return U
