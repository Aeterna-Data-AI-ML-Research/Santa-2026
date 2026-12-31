"""deep.py ID.. : deep single-target rebuild test on the live records (no engine runs).
For every target x with MINP or more private values (values no other target reaches except through x): K = everything else, SL = pair results of K,
F = SL op K. Looks for a way to build x from K with FEWER new values than its private chain has: exhaustive tree shapes for 1, 2, 3 new values,
four large families for 4 (env MAXN, default 4). Prints each hit and writes the shorter value set as a V line to deep_sets.txt."""
import sys,os,json,collections,time
import numpy as np
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
from lns import derive
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
MINP=int(os.environ.get('MINP',4)); MAXT=int(os.environ.get('MAXT',99)); MAXN=int(os.environ.get('MAXN',4)); U=np.uint64
def uniq(a):
    if len(a)<2: return a
    a.sort(); return a[np.concatenate(([True],a[1:]!=a[:-1]))]
def isin(T,c):
    if len(T)==0 or len(c)==0: return np.zeros(len(c),bool)
    i=np.searchsorted(T,c); i[i>=len(T)]=len(T)-1; return T[i]==c
def inv(Y,A,L,table=None,keep=True,x=0,K=None):
    """z such that Y[i] = z op a or a op z for some a in A. keep: return (z, i) of all; table: return only those z that are in table."""
    zs=[]; ix=[]; Lu=U(L); Af=A.astype(np.float64); ch=max(1,4000000//max(1,len(A)))
    for s in range(0,len(Y),ch):
        y=Y[s:s+ch][:,None]; a=A[None,:]; ii=np.broadcast_to(np.arange(s,s+y.shape[0])[:,None],(y.shape[0],len(A)))
        parts=[]
        m=y>a; parts.append(((y-a)[m],ii[m]))
        t=y+a; m=t<=Lu; parts.append((t[m],ii[m]))
        m=a>y; parts.append(((a-y)[m],ii[m]))
        a1=np.maximum(a,U(1)); m=(a>1)&(y%a1==0); parts.append(((y//a1)[m],ii[m]))
        m=(a>1)&(y.astype(np.float64)*Af[None,:]<=float(L)*1.0000001); t=(y*a)[m]; i2=ii[m]; m2=t<=Lu; parts.append((t[m2],i2[m2]))
        y1=np.maximum(y,U(1)); m=(y>1)&(a>y)&(a%y1==0); parts.append(((a//y1)[m],ii[m]))
        z=np.concatenate([p[0] for p in parts]); i=np.concatenate([p[1] for p in parts]); m=(z>1)&(z!=U(x))
        if table is not None: m&=isin(table,z)
        zs.append(z[m]); ix.append(i[m])
    return np.concatenate(zs) if zs else np.zeros(0,U), np.concatenate(ix) if ix else np.zeros(0,np.int64)
def dedup(z,i):
    o=np.argsort(z,kind='stable'); z=z[o]; i=i[o]; m=np.concatenate(([True],z[1:]!=z[:-1])) if len(z) else np.zeros(0,bool); return z[m],i[m]
def explain(v,Ks,L,SLs,depth):
    """one derivation of v from the kept values with at most depth new values besides v: list of new values, v last"""
    for a in Ks:
        for z in (v-a,v+a,a-v):
            if z>0 and z in Ks: return [v]
        if a>1 and ((v%a==0 and v//a in Ks) or (v*a in Ks and v*a<=L)): return [v]
        if v>1 and a%v==0 and a//v in Ks: return [v]
    return None
B=rd(S+'live/best.csv'); tot=collections.Counter(); t00=time.time(); out=open(S+'deep_sets.txt','a')
for arg in sys.argv[1:]:
    k='scored_'+arg[-4:]; p=P[k]; order,par=derive(p,B[k]); T=[t for t in p.targets if t in par]; L=p.limit; pv={}; ds={}
    for x in T:
        seen=set(); st=[t for t in T if t!=x]
        while st:
            z=st.pop()
            if z in seen: continue
            seen.add(z)
            for u in par[z]:
                if u in par and u!=x and u not in seen: st.append(u)
        dep={x}
        for z in order:
            if any(u in dep for u in par[z]): dep.add(z)
        pv[x]=seen; ds[x]=dep
    cand=[x for x in T if len(order)-len(pv[x])-1>=MINP]
    print(k,'record',len(order),'| targets with %d+ private values: %d'%(MINP,len(cand)),flush=True)
    for x in cand[:MAXT]:
        t0=time.time(); pr=len(order)-len(pv[x])-1; Ks=(set(pv[x])-ds[x])|set(p.starts); K=np.array(sorted(Ks),dtype=U); n=len(K); Lu=U(L); xs=np.array([x],dtype=U)
        A,Bm=np.meshgrid(K,K); iu=np.triu_indices(n); A=A[iu]; Bm=Bm[iu]; hi=np.maximum(A,Bm); lo=np.minimum(A,Bm); parts=[hi+lo,hi-lo]
        ok=(lo>1)&(hi.astype(np.float64)*lo.astype(np.float64)<=float(L)); parts.append(hi[ok]*lo[ok]); dv=(lo>1)&(hi%np.maximum(lo,U(1))==0); parts.append(hi[dv]//lo[dv])
        SL=uniq(np.concatenate(parts)); SL=SL[(SL>1)&(SL<=Lu)&(SL!=U(x))]; SL=np.setdiff1d(SL,K)
        hits=[]            # (new values needed, shape, deepest value found)
        def note(nn,shape,z):
            if len(z): hits.append((nn,shape,len(z),int(z[0])))
        C1,_=inv(xs,K,L,x=x); C1=uniq(C1); C1=np.setdiff1d(C1,K)
        note(1,'s op k',C1[isin(SL,C1)])
        if not hits:
            z,_=inv(C1,K,L,table=SL,x=x); note(2,'(s op k) op k',z)
            z,_=inv(xs,SL,L,table=SL,x=x); note(2,'s op s',z)
        C2=None
        if not hits and pr>=4 and MAXN>=3:
            C2,_=inv(C1,K,L,x=x); C2=uniq(C2); C2=np.setdiff1d(C2,K)
            z,_=inv(C2,K,L,table=SL,x=x); note(3,'((s op k) op k) op k',z)
            z,_=inv(C1,SL,L,table=SL,x=x); note(3,'(s op s) op k',z)
            C1s,_=inv(xs,SL,L,x=x); C1s=uniq(C1s); C1s=np.setdiff1d(C1s,K)
            z,_=inv(C1s,K,L,table=SL,x=x); note(3,'(s op k) op s',z)
        nF=0
        if not hits and pr>=5 and MAXN>=4:
            fs=[]
            for kk in K:
                fs.append(SL+kk); fs.append(np.where(SL>kk,SL-kk,kk-SL))
                if kk>1:
                    m=SL[SL.astype(np.float64)*float(kk)<=float(L)]; fs.append(m*kk); fs.append(SL[SL%kk==0]//kk)
            F=np.concatenate(fs); del fs; F=F[(F>1)&(F<=Lu)&(F!=U(x))]; F=uniq(F); nF=len(F)
            z,_=inv(C2,K,L,table=F,x=x); note(4,'(((s op k) op k) op k) op k',z)
            z,_=inv(xs,F,L,table=F,x=x); note(4,'f op f',z)
            z,_=inv(C1s,K,L,table=F,x=x); note(4,'((s op k) op k) op s',z)
            z,_=inv(C1,SL,L,table=F,x=x); note(4,'((s op k) op s) op k',z)
            del F
        tot['targets']+=1; tot['private %d'%pr]+=1
        if hits: tot['hit']+=1; tot['hit private %d'%pr]+=1
        print('   target %d bits, private %d, kept %d, pair results %d, two-step %d | %s  (%.0f s)'%(x.bit_length(),pr,n,len(SL),nF,'; '.join('%d new: %s x%d e.g. %d'%h for h in hits) or 'none shorter',time.time()-t0),flush=True)
        for h in hits: out.write('H %s %d %d %d %s %d\n'%(k,x,pr,h[0],h[1].replace(' ','_'),h[3])); out.flush()
print(dict(tot),'%.0f s'%(time.time()-t00))
