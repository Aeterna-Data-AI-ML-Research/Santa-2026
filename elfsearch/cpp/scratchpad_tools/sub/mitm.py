"""mitm.py ID [strong|own] : prototype of the exhaustive 4-new-value rebuild. For every target of the tail:18 sub-problem with p >= 4 private values
(values that only this target needs): K = the set without the target and its private values; SL = pair results of K; F2 = SL (+,-) K;
count the exact ways to write the target as A + B or A - B with A, B in F2 (4 new values), and A op P with P in SL (3 new values)."""
import sys,collections,time
import numpy as np
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
import lns
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
a=sys.argv[1]; which=sys.argv[2] if len(sys.argv)>2 else 'strong'
line,m=lns.make('scored_'+a,18,'tail',1); t=line.split(); L=int(t[1]); ns=int(t[2]); st=[int(x) for x in t[3:3+ns]]; nt=int(t[3+ns]); tg=[int(x) for x in t[4+ns:4+ns+nt]]; cone=[int(x) for x in t[5+ns+nt:]]
if which!='strong': cone=[int(x) for x in open(S+'farm/feeds/%s_%s.txt'%(which,a)).read().split()[5+ns+nt:]]
def closure(vals,ban=()):
    have=set(st); pend=set(vals)-have-set(ban); ch=True
    while ch and pend:
        ch=False; hs=sorted(have)
        for z in list(pend):
            ok=False
            for x in hs:
                if (z-x in have and z-x>0) or (x-z in have) or (z+x in have): ok=True; break
                if x>1 and ((z%x==0 and z//x in have) or (z*x in have)): ok=True; break
            if ok: have.add(z); pend.discard(z); ch=True
    return have
V=set(cone); T=set(tg); priv=collections.defaultdict(list)
for v in sorted(V-T):
    h=closure(V,(v,)); lost=[z for z in tg if z not in h]
    if len(lost)==1: priv[lost[0]].append(v)
print(a,which,len(V),'values; private values per target:',sorted(len(priv[z]) for z in tg))
for x in sorted(tg,key=lambda z:-len(priv[z])):
    p=len(priv[x])
    if p<4: break
    t0=time.time(); K0=closure(V,[x]+priv[x]); K=np.array(sorted(K0),dtype=np.uint64); n=len(K)
    A,B=np.meshgrid(K,K); A=A[np.triu_indices(n)]; B=B[np.triu_indices(n)]           # A >= B? (meshgrid: A varies along columns)
    hi=np.maximum(A,B); lo=np.minimum(A,B); parts=[hi+lo,hi-lo]
    ok=(lo>1)&(hi.astype(np.float64)*lo.astype(np.float64)<=float(L)); parts.append(hi[ok]*lo[ok])
    dv=(lo>1)&(hi%np.maximum(lo,1)==0); parts.append(hi[dv]//lo[dv])
    SL=np.unique(np.concatenate(parts)); SL=SL[(SL>0)&(SL<=L)&(SL!=x)]; SL=np.setdiff1d(SL,K)
    P,Kk=np.meshgrid(SL,K); P=P.ravel(); Kk=Kk.ravel(); F=np.concatenate([P+Kk,np.where(P>Kk,P-Kk,Kk-P)]); del P,Kk
    F=F[(F>0)&(F<=L)&(F!=x)]; F=np.unique(F)
    xs=np.uint64(x)
    # n = 3: x = A op P, A in F2, P in SL (sum, both differences)
    c3=int(np.isin(xs-SL[SL<xs],F).sum())+int(np.isin(SL[SL>xs]-xs,F).sum())+int(np.isin(xs+SL[SL<=np.uint64(L)-xs],F).sum())
    # n = 4: x = A + B and x = A - B, A, B in F2
    lo4=F[F<xs]; c4s=int(np.isin(xs-lo4,F).sum())//2
    hi4=F[F>xs]; c4d=int(np.isin(hi4-xs,F).sum())
    print('  target %d bits, %d private values: K %d, pair results %d, two-step values %d | ways with 3 new values: %d, with 4: %d sums + %d differences (%.0f s)'%(int(x).bit_length(),p,n,len(SL),len(F),c3,c4s,c4d,time.time()-t0),flush=True)
    # n = 4, second shape: x = y op k, y = A +- P (A in F2, P in SL)
    c4b=0; ex=None; Ki=[int(k) for k in K]; Lu=np.uint64(L)
    def cnt(y):
        global ex
        yu=np.uint64(y); c=0
        for cand,pp in ((yu-SL[SL<yu],SL[SL<yu]),(SL[SL>yu]-yu,SL[SL>yu]),(yu+SL[SL<=Lu-yu],SL[SL<=Lu-yu])):
            if len(cand)==0: continue
            i=np.searchsorted(F,cand); i[i>=len(F)]=len(F)-1; hit=F[i]==cand; c+=int(hit.sum())
            if hit.any() and ex is None: ex=(int(y),int(cand[hit][0]),int(pp[hit][0]))
        return c
    ys=set()
    for k in Ki:
        for y in (x-k,x+k,k-x):
            if 3<y<=L and y!=x and y not in K0: ys.add(y)
        if k>1 and x%k==0: ys.add(x//k)
        if k>1 and x*k<=L: ys.add(x*k)
    for y in ys: c4b+=cnt(y)
    print('     second shape x = (A +- P) op k: %d middle values tried, %d ways%s'%(len(ys),c4b,(' e.g. y=%d A=%d P=%d'%ex) if ex else ''),flush=True)
