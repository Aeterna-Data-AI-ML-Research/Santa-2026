import json,math,statistics as st
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; B=rd(S+'best.csv'); R=json.load(open(S+'rough.json')); A=json.load(open(S+'starts_all.json'))
def feats(k,vals):
    p=P[k]; L=p.limit; T=set(p.targets); S0=set(p.start_set); V=set(vals)|S0; o=sorted(V); need={v:set() for v in V}
    # derivation: recipes of each value from values of the set
    rec={v:[] for v in V}; pairs=set()
    for i,a in enumerate(o):
        for b in o[:i+1]:
            Z=[a+b,a-b,a*b]; 
            if b and a%b==0: Z.append(a//b)
            for z in Z:
                if 0<z<=L:
                    pairs.add(z)
                    if z in rec and z!=a and z!=b: rec[z].append((a,b))
    # necessary sets (dominators): what each target needs
    N={v:({v} if v not in S0 else set()) for v in V}; order=[v for v in V if v in S0]; got=set(order); N={v:set() for v in order}; ch=True
    while len(got)<len(V):
        ad=[v for v in V if v not in got and any(a in got and b in got for a,b in rec[v])]
        if not ad: break
        for v in ad: N[v]=set.intersection(*[N[a]|N[b] for a,b in rec[v] if a in got and b in got])|{v}
        got|=set(ad)
    for _ in range(12):
        c=False
        for v in V-S0:
            if v not in N: continue
            q=[N[a]|N[b] for a,b in rec[v] if a in N and b in N]
            if q: n=set.intersection(*q)|{v}; 
            if q and n!=N[v]: N[v]=n; c=True
        if not c: break
    use={}
    for t in T:
        for v in N.get(t,()): 
            if v!=t: use[v]=use.get(v,0)+1
    I=V-S0-T; n=len(V-S0); lg=[math.log2(v) for v in I]
    return dict(length=n,private=sum(use.get(v,0)==1 for v in I)/n,shared2_4=sum(2<=use.get(v,0)<=4 for v in I)/n,shared5=sum(use.get(v,0)>=5 for v in I)/n,free=sum(use.get(v,0)==0 for v in I)/n,small10=sum(v<1024 for v in I)/n,small20=sum(v<2**20 for v in I)/n,big40=sum(v>2**40 for v in I)/n,median_bits=st.median(lg),recipes=sum(len(rec[v]) for v in V)/n,pairs_per_n2=len(pairs)/len(V)**2,small_pairs=sum(z<2**16 for z in pairs)/len(V),target_uses=sum(use.get(t,0)>0 for t in T)/len(T))
K=[k for k in R if 95<=len(B[k])<=145 and any(len(v)>=1.1*len(B[k]) for v in R[k]) and A.get(k)][:46]; F=[]
for k in K:
    b=feats(k,[x for x in dict.fromkeys(replay(P[k],B[k]))]); l=feats(k,A[k][0][3]); r=feats(k,max(R[k],key=len)); F.append((b,l,r))
print(len(F),'puzzles;  feature: record, other near-record, rough | rough minus record (standard errors)')
for f in F[0][0]:
    d=[x[2][f]-x[0][f] for x in F]; print('%-13s %8.3f %8.3f %8.3f | %+.3f (%.1f)'%(f,st.mean(x[0][f] for x in F),st.mean(x[1][f] for x in F),st.mean(x[2][f] for x in F),st.mean(d),st.mean(d)/(st.stdev(d)/len(d)**.5+1e-12)))
