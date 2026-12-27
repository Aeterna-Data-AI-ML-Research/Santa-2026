"""hints.py : from gscan output keep the hidden shared values that the record program does not already explain -> live/hints.json {id: [[score, g, [[target, offset, cofactor], ...]], ...]}"""
import json,math,sys,collections
from run_vsa import rd,P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; B=rd(S+'live/best.csv'); lb=math.log2
def dag(k):
    p=P[k]; r=list(p.starts)+[None]*48; anc={s:frozenset() for s in p.starts}; 
    for op,a,b,d in B[k]:
        x,y=r[a],r[b]; v=x+y if op=='+' else x-y if op=='-' else x*y if op=='*' else x//y; r[d]=v
        if v not in anc: anc[v]=anc[x]|anc[y]|{x,y}
    return anc
H=collections.defaultdict(list); ev=0; un=0
for l in open(S+'gs_all.out'):
    a=l.split(); H[a[1]].append((int(a[3]),float(a[4]),[tuple(map(int,z.split(':'))) for z in a[8:]]))
out={}
for k,hs in H.items():
    anc=dag(k); V=set(anc); res=[]
    for g,sig,z in hs:
        if g in V: continue
        z=[q for q in z if abs(q[1])<1e6 and abs(q[1])*1000<q[0]]   # an offset as large as the target is no evidence
        if len(z)<2: continue
        by={}
        for t,o,c in z:      # cheapest way per target: cofactor in the set first, then small
            q=(0 if c in V or c==1 else 1+lb(c)/8, abs(o)); 
            if t not in by or q<by[t][0]: by[t]=(q,o,c)
        # number of targets that share no large value with an earlier one: big = largest common ancestor (or the target itself)
        grp=[]
        for t in sorted(by,key=lambda t:len(anc[t])):
            for G in grp:
                u=G[0]; com=(anc[t]|{t})&(anc[u]|{u}); m=max(com,default=1)
                if lb(m)>=.8*lb(g): G.append(t); break
            else: grp.append([t])
        if len(grp)<2: continue
        cost=sum(by[G[0]][0][0] for G in grp); res.append((round((len(grp)-1)*lb(g)/8-cost*.5+lb(max(1,sig))/20,2),g,[[t,by[t][1],by[t][2]] for t in by],len(grp)))
    res.sort(key=lambda x:-x[0]); keep=[]
    for x in res:
        if all(not(math.gcd(x[1],y[1])>min(x[1],y[1])/50) for y in keep): keep.append(x)   # multiples and divisors of the same hidden value: best one only
    if keep: out[k]=keep[:12]
json.dump(out,open(S+'live/hints.json','w'))
print('puzzles with hits',len(H),'with unexplained shared values',len(out),'values',sum(map(len,out.values())))
for k in sorted(out,key=lambda k:-out[k][0][0])[:25]: x=out[k][0]; print(k,len(B[k]),'score',x[0],'g',x[1],'%.0f bits'%lb(x[1]),'groups',x[3],x[2][:4])
