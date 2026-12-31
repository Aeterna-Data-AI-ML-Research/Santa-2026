"""plan2.py ids : for the 10-target part of a record (lns priv:10, seed 1): the cheapest plan of each target from the KEPT values alone, searched
exhaustively up to 2 new non-target values, against the number of values the record itself spends only on that target."""
import sys,json,collections
sys.path.insert(0,'.')
from run_vsa import rd,P
import lns
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
B=rd(S+'live/best.csv')
def inv(T,k,L):
    o=[T+k]
    if T>k: o.append(T-k)
    if k>T: o.append(k-T)
    if k>1:
        if T%k==0: o.append(T//k)
        if T*k<=L: o.append(T*k)
    if T>1 and k%T==0 and k//T>1: o.append(k//T)
    return o
def best_plan(T,K,PR,L):
    if T in PR: return 0
    for k in K:
        for z in inv(T,k,L):
            if z in PR: return 1
    for y in PR:
        for z in inv(T,y,L):
            if z in PR: return 2
    for k2 in K:
        for z in inv(T,k2,L):
            for k1 in K:
                for z2 in inv(z,k1,L):
                    if z2 in PR: return 2
    return 9
for a in sys.argv[1:]:
    k='scored_'+a[-4:]; p=P[k]; L=p.limit; line,m=lns.make(k,10,'priv',1,B); order,par=lns.derive(p,B[k]); D=m['targets']; K=sorted(set(m['keepvals'])|set(p.starts))
    cs=set(z for z in order if z not in set(K)); need=collections.defaultdict(set)
    for z in reversed(order):
        if z in cs:
            if z in D: need[z].add(z)
            for u in par[z]:
                if u in cs: need[u]|=need[z]
    PR=set()
    for i,x in enumerate(K):
        for y in K[i:]:
            PR.add(x+y); PR.add(y-x)
            if x*y<=L: PR.add(x*y)
            if x>1 and y%x==0: PR.add(y//x)
    PR.discard(0); row=[]
    for T in D:
        mine=sum(1 for z in cs if z!=T and need[z]=={T}); sh=sum(1 for z in cs if z!=T and T in need[z] and len(need[z])>1)
        row.append((T.bit_length(),best_plan(T,K,PR,L),mine,sh))
    print(k[-4:],'part',m['cone'],'kept',len(K),'pair results',len(PR),'| per target (bits, cheapest plan from kept values alone [9 = needs 3+], record: own values, shared values):')
    print('    ',row,'| targets with a plan of at most 2:',sum(1 for r in row if r[1]<=2),'| the record is cheaper than any 2-value plan on',sum(1 for r in row if r[1]>r[2]+r[3]),flush=True)
