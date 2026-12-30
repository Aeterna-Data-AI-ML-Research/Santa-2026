"""relate.py [ids] : planted relations between targets, used directly.

29 Dec: in 55+ puzzles a large target is a small multiple of another target plus a small number, Ti = q*Tj + D (random numbers: 0 hits in 1000 puzzles).
For every pair of targets this tries   Ti = q*(Tj + c2) + c1   with q, c2, c1 each already in the record (or one pair result of it),
drops the values only Ti needed, and writes the value set as a V line to rel_sets.txt when it is shorter (fit.py places and referees it).
Forms: q*(Tj+c2)+c1, and Tj*Tk + c1 (a product of two targets)."""
import sys,json,collections
from run_vsa import rd,P,HERE
from lns import derive
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
def pairs(pool,L,cap=1<<62):
    R={}; pl=sorted(pool)
    for i,a in enumerate(pl):
        for b in pl[i:]:
            for z in (a+b,b-a,a*b,b//a if a>1 and b%a==0 else 0):
                if 0<z<=L and z<=cap and z not in R: R[z]=(a,b)
    return R
def scan(k,B,out=None,verbose=True):
    p=P[k]; order,par=derive(p,B[k]); T=set(p.targets); L=p.limit; S0=set(p.starts); oset=set(order)
    need=collections.defaultdict(set); anc=collections.defaultdict(set)
    for z in reversed(order):
        if z in T: need[z].add(z)
        for u in par[z]:
            if u in par: need[u]|=need[z]
    for z in order:
        for u in par[z]:
            if u in par: anc[z].add(u); anc[z]|=anc[u]
    best=None; found=[]
    Ts=sorted(T)
    for x in Ts:
        if x not in par: continue
        priv=[z for z in order if z!=x and need[z]=={x}]
        if len(priv)<1: continue
        gone=set(priv)|{x}
        pool=S0|set(z for z in order if z not in gone)
        small=sorted(v for v in pool if v<(1<<16))
        PR=None
        def cost(v):
            """(extra values, list) to have |v| available"""
            nonlocal PR
            v=abs(v)
            if v==0 or v in pool: return 0,[]
            if PR is None: PR=pairs(pool,L,1<<34)
            if v in PR: return 1,[v]
            return 9,None
        for y in Ts:
            if y==x or y not in pool and y not in S0: continue
            if x in anc[y] or y.bit_length()<12: continue
            cands=[]
            if x>y:
                q0=x//y
                for q in {q0,q0+1}:
                    if q<1: continue
                    D=x-q*y
                    if abs(D)>(1<<22)+q*(1<<16): continue
                    cq,vq=cost(q) if q>1 else (0,[])
                    if cq>1: continue
                    # A) no inner shift
                    cd,vd=cost(D)
                    if cd<=1: cands.append((cq+cd+(1 if q>1 and D!=0 else 0),vq+vd+([q*y] if q>1 and D!=0 else [])))
                    # B) inner shift c2 from the pool
                    if q>1:
                        for c2 in small:
                            for sg in (1,-1):
                                w=y+sg*c2; c1=x-q*w
                                if w<=0 or w>L or abs(c1)>(1<<34): continue
                                cc,vc=cost(c1)
                                if cc<=1:
                                    nv=vq+vc+([w] if w not in pool else [])+([q*w] if c1!=0 and q*w not in pool else [])
                                    cands.append((len(nv),nv))
            # C) product of two targets
            if y*y<=x+(1<<22) or True:
                for t in Ts:
                    if t<y or t==x or (t not in pool and t not in S0) or x in anc[t]: continue
                    if y*t>L: break
                    D=x-y*t
                    if abs(D)>(1<<34): continue
                    cd,vd=cost(D)
                    if cd<=1: cands.append((cd+(1 if D!=0 else 0),vd+([y*t] if D!=0 else [])))
            for c,nv in cands:
                nv=[v for v in dict.fromkeys(nv) if v not in pool]
                g=len(priv)-len(nv)
                if g>0:
                    found.append((g,x.bit_length(),y.bit_length(),len(priv)))
                    if not best or g>best[0]: best=(g,x,y,priv,nv)
    if verbose and found: print(k,'record',len(order),'gains',sorted(set(found),reverse=True)[:5])
    if best:
        g,x,y,priv,nv=best; gs=set(priv); vals=[z for z in order if z not in gs]+nv
        if out is not None: out.write('V %s %d %s\n'%(k,len(vals),' '.join(map(str,vals)))); out.flush()
    return best[0] if best else 0
if __name__=='__main__':
    B=rd(S+'live/best.csv'); ids=['scored_'+a[-4:] for a in sys.argv[1:]] or sorted(B)
    out=open(HERE+'/rel_sets.txt','a'); n=g=0
    for k in ids:
        b=scan(k,B,out); n+=b>0; g+=b
    print('puzzles with a gain:',n,'steps:',g)
