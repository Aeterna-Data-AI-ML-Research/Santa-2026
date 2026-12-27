"""cfscan.py : hidden common values without knowing the offsets. t1/t2 = c/d up to a tiny error shows as a huge partial quotient of the continued fraction."""
import math,json,collections
from priv import *
lb=math.log2; D=json.load(open(S+'live/bound.json'))
def anomalies(a,b,A):      # convergents p/q of a/b followed by a partial quotient > A
    out=[]; h0,h1,k0,k1=0,1,1,0; x,y=a,b; 
    while y:
        q=x//y; 
        if q>A and k1>0 and h1>0: out.append((h1,k1,q))
        h0,h1=h1,q*h1+h0; k0,k1=k1,q*k1+k0; x,y=y,x-q*y
        if k1>10**9: break
    else:
        out.append((h1,k1,10**18))   # exact ratio
    return out
if __name__=='__main__':
    tot=collections.Counter(); res={}
    for k,(g,n,ns,mb,sd,m) in D.items():
        if n<100 or sd<1.5: continue
        T=sorted(t for t in P[k].targets if t>1e8); pc,own,mk=private(k); r=[]
        for i,a in enumerate(T):
            for b in T[:i]:
                for c,d,q in anomalies(a,b,10**6):
                    X=a/c; 
                    if X<1e5: continue
                    r.append((round(lb(min(q,1e18)),1),a,b,c,d,round(lb(X),1),pc[a],pc[b]))
        res[k]=r; tot[min(len(r),20)]+=1
    json.dump(res,open(S+'live/cf.json','w')); print('puzzles by number of anomalous pairs',sorted(tot.items()))
    L=[(k,x) for k,r in res.items() for x in r]; print('pairs',len(L),'both chains long',sum(x[6]>=3 and x[7]>=3 for _,x in L),'one long',sum(max(x[6],x[7])>=4 for _,x in L))
    for k,x in sorted((q for q in L if q[1][6]>=3 and q[1][7]>=3),key=lambda q:-q[1][5])[:25]: print(k,len(B[k]),'t1 %d t2 %d ratio %d/%d X %.1f bits, quotient 2^%.1f, private %d %d'%(x[1],x[2],x[3],x[4],x[5],x[0],x[6],x[7]))
