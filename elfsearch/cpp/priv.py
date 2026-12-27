"""priv.py : private chain (values only one target needs) of every target in the record programs"""
import math,collections,json
from run_vsa import rd,P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; B=rd(S+'live/best.csv')
def dag(k):
    p=P[k]; r=list(p.starts)+[None]*48; mk={}
    for op,a,b,d in B[k]:
        x,y=r[a],r[b]; v=x+y if op=='+' else x-y if op=='-' else x*y if op=='*' else x//y; r[d]=v
        if v not in mk and v not in p.start_set: mk[v]=(x,op,y)
    return mk
def private(k,mk=None):
    mk=mk or dag(k); T=set(P[k].targets); order=list(mk); need={}
    # reach[v] = set of targets that need v (stop at targets: a target used by another is its own root)
    own={v:set() for v in order}
    for v in reversed(order):
        if v in T: own[v]={v}
        for z in (mk[v][0],mk[v][2]):
            if z in own and z not in T: own[z]|=own[v]
    pc=collections.Counter(); 
    for v in order:
        if len(own[v])==1: pc[next(iter(own[v]))]+=1
    return pc,own,mk
if __name__=='__main__':
    H=collections.Counter(); bits=collections.defaultdict(list); sh=pr=0; per={}
    for k in B:
        if len(B[k])<75: continue
        pc,own,mk=private(k); s=sum(pc.values()); pr+=s; sh+=len(mk)-s
        for t,c in pc.items(): H[c]+=1; bits[int(math.log2(t)//6*6)].append(c)
    print('private instructions',pr,'shared',sh,'chain length histogram',sorted(H.items()),'instructions by length',[(c,c*n) for c,n in sorted(H.items())])
    for b in sorted(bits): x=bits[b]; print(b,'bit targets',len(x),'mean private chain %.2f'%(sum(x)/len(x)),'share >=4: %.2f'%(sum(c>=4 for c in x)/len(x)))
