"""mitm2.py ID.. : for whole live records. Private chain of every target from the engine's probe (VSA_FX); for each target with MINP or more private values:
K = what is derivable without the target and its private values, SL = pair results of K, F2 = SL (+,-,*) K. Counts the exact ways to rebuild the target with
3 new values (A op P: must be 0 if the engine's exhaustive shapes are complete) and with 4 new values in three families:
 A: x = A +- B, A and B in F2;  B: x = (A +- P) op k;  E: x = A +- k1 +- k2 +- k3 (A in F2... as P +- k chain)."""
import sys,os,subprocess,collections,time,random
import numpy as np
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
MINP=int(os.environ.get('MINP',5)); MAXT=int(os.environ.get('MAXT',3)); ENV={**os.environ,'VSA_NM':'600','VSA_K1':'100','VSA_UP':'0','VSA_RL':'0'}
tot=collections.Counter(); hist=collections.Counter(); t00=time.time()
for a in sys.argv[1:]:
    t=open(S+'farm/feeds/rec_%s.txt'%a).read().split(); L=int(t[1]); ns=int(t[2]); st=[int(x) for x in t[3:3+ns]]; nt=int(t[3+ns]); tg=[int(x) for x in t[4+ns:4+ns+nt]]; V=[int(x) for x in t[5+ns+nt:]]
    n=len(V)+ns+60; w=3 if n<=192 else 4 if n<=256 else 5 if n<=320 else 6 if n<=384 else 7; line=' '.join(t)+'\n'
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
    priv={}
    for x in tg:
        if x in st: continue
        o=subprocess.run([S+'sub/vel%d'%w,'1','1','0.3','0.3','.8',str(len(V)),'10','0'],input=line,capture_output=True,text=True,env={**ENV,'VSA_FX':str(x)}).stdout
        pr=[l for l in o.splitlines() if l[:3]=='PR ']; priv[x]=[int(y) for y in pr[0].split('|')[0].split()[1:]] if pr else []
    for x in tg:
        if x in priv: hist[min(len(priv[x]),8)]+=1
    cand=[x for x in tg if x in priv and len(priv[x])>=MINP]; random.seed(int(a)); random.shuffle(cand)
    print(a,'record',len(V),'targets',len(tg),'private values per target:',sorted(len(v) for v in priv.values()),'| testing',min(len(cand),MAXT),flush=True)
    for x in cand[:MAXT]:
        p=len(priv[x]); t0=time.time(); K0=closure(V,[x]+priv[x]); K=np.array(sorted(K0),dtype=np.uint64); n=len(K); Lu=np.uint64(L); xs=np.uint64(x)
        A,B=np.meshgrid(K,K); iu=np.triu_indices(n); A=A[iu]; B=B[iu]; hi=np.maximum(A,B); lo=np.minimum(A,B); parts=[hi+lo,hi-lo]
        ok=(lo>1)&(hi.astype(np.float64)*lo.astype(np.float64)<=float(L)); parts.append(hi[ok]*lo[ok]); dv=(lo>1)&(hi%np.maximum(lo,1)==0); parts.append(hi[dv]//lo[dv])
        SL=np.unique(np.concatenate(parts)); SL=SL[(SL>0)&(SL<=Lu)&(SL!=xs)]; SL=np.setdiff1d(SL,K)
        fs=[]
        for k in K:
            fs.append(SL+k); fs.append(np.where(SL>k,SL-k,k-SL))
            if k>1: m=SL[SL.astype(np.float64)*float(k)<=float(L)]; fs.append(m*k)
        F=np.concatenate(fs); del fs; F=F[(F>0)&(F<=Lu)&(F!=xs)]; F=np.unique(F)
        def inF(c):
            i=np.searchsorted(F,c); i[i>=len(F)]=len(F)-1; return F[i]==c
        c3=int(inF(xs-SL[SL<xs]).sum())+int(inF(SL[SL>xs]-xs).sum())+int(inF(xs+SL[SL<=Lu-xs]).sum())
        lo4=F[F<xs]; cA=int(inF(xs-lo4).sum())//2+int(inF(F[F>xs]-xs).sum())
        # family B: x = y op k, y = A +- P
        ys=set(); Ki=[int(k) for k in K]
        for k in Ki:
            for y in (x-k,x+k,k-x):
                if 3<y<=L and y!=x and y not in K0: ys.add(y)
            if k>1 and x%k==0: ys.add(x//k)
            if k>1 and x*k<=L: ys.add(x*k)
        cB=0
        for y in ys:
            yu=np.uint64(y)
            for c in (yu-SL[SL<yu],SL[SL>yu]-yu,yu+SL[SL<=Lu-yu]):
                if len(c): cB+=int(inF(c).sum())
        # family E: x = A +- k1 +- k2 (A in F2: P, P op k, then two more steps = 4 new values)
        ka=np.array(Ki,dtype=np.int64); s2=np.unique(np.concatenate([(ka[:,None]+ka[None,:]).ravel(),(ka[:,None]-ka[None,:]).ravel()])); c=np.int64(x)-s2; c=c[(c>0)&(c<=L)].astype(np.uint64); cE=int(inF(c).sum())
        tot['targets']+=1; tot['with3']+=c3>0; tot['withA']+=cA>0; tot['withB']+=cB>0; tot['withE']+=cE>0; tot['any4']+=(cA+cB+cE)>0
        print('   target %d bits, %d private: K %d, pair results %d, two-step values %d | 3 new: %d | 4 new: A %d, B %d, E %d  (%.0f s)'%(x.bit_length(),p,n,len(SL),len(F),c3,cA,cB,cE,time.time()-t0),flush=True)
print('private values per target, all puzzles:',sorted(hist.items())); print(dict(tot),'%.0f s'%(time.time()-t00))
