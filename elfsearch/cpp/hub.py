"""hub.py ID.. : common-ancestor ("hub") diagnostic on the current records.

For every target x that no other value is built from, with p(x) values that only x needs: A1(x) = values z with x = z op q for a kept value q,
A2(x) = the same one level further back. A value h outside the kept pool that is an ancestor of TWO such targets (depths d1, d2 <= 2) and is itself
c steps from the kept pool (c = 1: a pair result, c = 2: one step from a pair result) replaces both private chains:
    gain = p(x1) + p(x2) - (c + (d1-1) + (d2-1)).
The engine finds such a hub only through a chain of neutral single-target moves; this looks for it directly.
Prints the positive-gain hubs and appends the best whole value set per puzzle as a V line to hub_sets.txt (fit.py places and referees it)."""
import sys,json,collections,itertools,time
from run_vsa import rd,P,HERE
from lns import derive
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
def back(x,pool,L):
    """(z, q, how): x = z how q, z unknown"""
    out=[]
    for q in pool:
        if q==x: continue
        out.append((x+q,q,'-'))                 # x = z - q
        if x>q: out.append((x-q,q,'+'))         # x = z + q
        if q>x: out.append((q-x,q,'r-'))        # x = q - z
        if q>1:
            if x*q<=L: out.append((x*q,q,'/'))  # x = z / q
            if x%q==0: out.append((x//q,q,'*')) # x = z * q
            if q%x==0 and q//x>1: out.append((q//x,q,'r/'))   # x = q / z
    return out
def pairres(pool,L):
    R={}; pl=sorted(pool)
    for i,a in enumerate(pl):
        for b in pl[i:]:
            for z in (a+b,b-a,a*b if a*b<=L else 0,b//a if a>1 and b%a==0 else 0):
                if z>0 and z not in R: R[z]=(a,b)
    return R
def scan(k,B,verbose=True):
    p=P[k]; order,par=derive(p,B[k]); T=set(p.targets); L=p.limit; S0=set(p.starts)
    need=collections.defaultdict(set)
    for z in reversed(order):
        if z in T: need[z].add(z)
        for u in par[z]:
            if u in par: need[u]|=need[z]
    free=[t for t in order if t in T and len(need[t])==1]
    priv=collections.defaultdict(list)
    for z in order:
        if len(need[z])==1 and z not in T: priv[next(iter(need[z]))].append(z)
    X=[t for t in free if len(priv[t])>=1]
    drop=set(v for t in X for v in priv[t])|set(X)
    pool=set(S0)|set(z for z in order if z not in drop)          # kept pool: no private value and none of the targets under study
    PR=pairres(pool,L)
    def cost(h):
        if h in pool: return 0,[]
        if h in PR: return 1,[h]
        for z,q,how in back(h,pool,L):
            if z in PR and z not in pool: return 2,[z,h]
        return 9,None
    anc={}                                                       # h -> {target: (depth, new values on the path excluding h and x)}
    for x in X:
        a1=back(x,pool,L); seen={}
        for z,q,how in a1:
            if z not in pool and z<=L and z not in seen: seen[z]=(1,[])
        for z,q,how in a1:
            if z in pool or z>L: continue
            for z2,q2,how2 in back(z,pool,L):
                if z2 not in pool and z2<=L and z2 not in seen: seen[z2]=(2,[z])
        for h,v in seen.items(): anc.setdefault(h,{})[x]=v
    best=None; found=[]
    for h,d in anc.items():
        if len(d)<2: continue
        c,hv=cost(h)
        if c>2: continue
        xs=sorted(d,key=lambda x:-(len(priv[x])-(d[x][0]-1)))
        tot=-c; use=[]
        for x in xs:
            g=len(priv[x])-(d[x][0]-1)
            if g>0 or len(use)<2: tot+=g; use.append(x)
        if tot>0:
            found.append((tot,c,[(x.bit_length(),len(priv[x]),d[x][0]) for x in use]))
            if not best or tot>best[0]: best=(tot,h,hv,use,d)
    if verbose: print(k,'record',len(order),'targets studied',len(X),'private values',sum(len(priv[x]) for x in X),'ancestor values',len(anc),'| hubs with gain:',len(found),sorted(found,reverse=True)[:4])
    if best:
        tot,h,hv,use,d=best; gone=set(v for x in use for v in priv[x]); new=list(hv)+[v for x in use for v in d[x][1]]
        vals=[z for z in order if z not in gone]+[v for v in new if v not in order]
        open(HERE+'/hub_sets.txt','a').write('V %s %d %s\n'%(k,len(vals),' '.join(map(str,vals))))
    return len(found),(best[0] if best else 0)
if __name__=='__main__':
    B=rd(S+'live/best.csv'); t=time.time(); n=g=0
    for a in sys.argv[1:]:
        f,b=scan('scored_'+a[-4:],B); n+=f>0; g+=b
    print('puzzles with a hub:',n,'sum of best gains:',g,'secs %.0f'%(time.time()-t))
