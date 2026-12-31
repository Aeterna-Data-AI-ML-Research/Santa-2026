"""essence2.py [MAXPAIRS] : smallest ESSENTIAL change behind a win, stronger minimiser than essence.py. Exact pairs (start file A, winning sets W of one run).
From the winning set, whole chains of the start are put back (a value of A with all of its ancestors in A that are missing), then values that are not in A are
dropped greedily while the set stays a valid program; the step is kept when the set is no larger and closer to A. Result = upper bound on the smallest change
(values out of A, values in) that makes the start shorter."""
import sys,json,re,os,random,time,statistics
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; MAXP=int(sys.argv[1]) if len(sys.argv)>1 else 99
def fv(path):
    t=open(path).read().split(); ns=int(t[2]); nt=int(t[3+ns]); nv=int(t[4+ns+nt]); return set(int(x) for x in t[5+ns+nt:5+ns+nt+nv])
def par(v,D,L):
    for a in D:
        for b in (v-a,a-v,v+a):
            if b in D: return (a,b)
        if v%a==0 and v//a in D: return (a,v//a)
        if a*v<=L and a*v in D: return (a,a*v)
        if a%v==0 and a//v in D: return (a,a//v)
    return None
def derive(V,st,L):      # parents of every value, or None when the set is not a valid program
    D=set(st); todo=set(V)-D; PR={}
    while todo:
        got=[]
        for v in todo:
            q=par(v,D,L)
            if q: got.append((v,q))
        if not got: return None
        for v,q in got: PR[v]=q; D.add(v)
        todo.difference_update(v for v,_ in got)
    return PR
def valid(V,st,L): return derive(V,st,L) is not None
def prune(T,A,st,L,tg):
    T=set(T); ch=True
    while ch:
        ch=False
        for h in sorted(T-A-tg,key=lambda x:random.random()):
            if valid(T-{h},st,L): T.discard(h); ch=True
    return T
pairs=[]
for l in open(S+'farm/farm.log',errors='replace'):
    if ' run ' not in l[:12] or 'feed=' not in l or ' WEAK' in l: continue
    m=re.search(r' end -(\d+)',l); f=re.search(r'feed=([\w-]+)',l); sd=re.search(r'seed (\d+)',l)
    if not (m and f and sd): continue
    k=l.split()[2]; fp=S+'farm/feeds/'+f.group(1)+'.txt'; wp=S+'live/farm_%s_%s.txt'%(k,sd.group(1))
    if os.path.exists(fp) and os.path.exists(wp): pairs.append((k,fp,wp,f.group(1)))
print('exact pairs:',len(pairs),flush=True); random.seed(2); out=[]
for k,fp,wp,fn in pairs[:MAXP]:
    p=P[k]; st=set(p.start_set); L=p.limit; tg=set(p.targets)-st; A=fv(fp)-st; t0=time.time()
    Ws=[set(int(x) for x in l.split()[3:])-st for l in open(wp) if l[:2]=='V ']; Ws=[w for w in Ws if len(w)<len(A)]
    if not Ws: continue
    n=min(len(w) for w in Ws); W=min([w for w in Ws if len(w)==n],key=lambda w:len(w-A)); PA=derive(A,st,L)
    if PA is None or not valid(W,st,L): print(k,'validity check disagrees, skipped'); continue
    def missing(a,H):
        G=set(); stack=[a]
        while stack:
            x=stack.pop()
            if x in H or x in st or x in G: continue
            G.add(x); stack.extend(PA[x])
        return G
    H=set(W); raw=len(A-W); ch=True; note=''
    while ch and time.time()-t0<900:
        ch=False
        for a in sorted(A-H,key=lambda a:(len(missing(a,H)),random.random())):
            G=missing(a,H); best=None
            for _ in range(3):
                T=prune(H|G,A,st,L,tg)
                if len(T)<=len(H) and len(T-A)<len(H-A) and (best is None or len(T-A)<len(best-A)): best=T
            if best is not None:
                if len(best)<len(H): note=' (and one value SHORTER than the win: %d)'%len(best)
                H=best; ch=True; break
    O=A-H; I=H-A; PH=derive(H,st,L)
    def anc(x,PR,memo):
        if x in memo: return memo[x]
        memo[x]=set(); r=set()
        for q in PR.get(x,()):
            if q not in st: r.add(q); r|=anc(q,PR,memo)
        memo[x]=r; return r
    mA={}; mH={}; tO=[t for t in tg if t in O or anc(t,PA,mA)&O]; tI=[t for t in tg if anc(t,PH,mH)&I]
    use=lambda x,PR,V: sum(1 for t in tg if x==t or x in anc(t,PR,mA if PR is PA else mH))
    shO=sorted(use(x,PA,A) for x in O); shI=sorted(use(x,PH,H) for x in I); bits=lambda V: sorted(x.bit_length() for x in V)
    mod={'targets_on_out':len(tO),'targets_on_in':len(tI),'ntargets':len(tg),'out_serving_2plus':sum(1 for u in shO if u>=2),'in_serving_2plus':sum(1 for u in shI if u>=2),'out_bits_median':bits(O)[len(O)//2],'in_bits_median':bits(I)[len(I)//2],'O':sorted(O),'I':sorted(I),'tO':sorted(tO)}
    print('     module: the %d values out serve %d of %d targets (%d of them serve 2+ targets); the %d values in serve %d targets (%d serve 2+); median size out %d bits, in %d bits'%(len(O),len(tO),len(tg),mod['out_serving_2plus'],len(I),len(tI),mod['in_serving_2plus'],mod['out_bits_median'],mod['in_bits_median']),flush=True)
    out.append([k,fn,len(A),n,raw,len(A-H),len(H-A),len(H),mod]); print('%s %-16s start %d -> %d | raw: %d out | essential: %d out, %d in, set size %d%s | %.0f s'%(k[-4:],fn[:16],len(A),n,raw,len(A-H),len(H-A),len(H),note,time.time()-t0),flush=True)
    json.dump(out,open(S+'essence3.json','w'))
    if len(H)<n: open(S+'essence3.V','a').write('V %s %d %s\n'%(k,len(H),' '.join(map(str,sorted(H)))))
if out: print('pairs %d | raw out: median %d | essential out: median %d, min %d, max %d'%(len(out),statistics.median(o[4] for o in out),statistics.median(o[5] for o in out),min(o[5] for o in out),max(o[5] for o in out)))
