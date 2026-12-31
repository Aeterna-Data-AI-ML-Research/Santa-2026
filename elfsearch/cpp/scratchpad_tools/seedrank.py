"""seedrank.py : can the right seed be ranked? For the 13 exact win pairs: all candidate seeds of the start program (values one step from two of its values),
scored by USES = how many values of the program could be rebuilt in one step from the seed and another value (without a cycle). Where do the seeds that led to a
win in the seed test (bw/seedtest.json) stand in that ranking, against the win's other new values and against random candidates?"""
import sys,json,statistics,collections
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
sys.path.insert(0,S)
from region import derive
E=json.load(open(S+'essence3.json')); T=json.load(open(S+'bw/seedtest.json'))
def score(A,st,tg,L):
    D=sorted(set(A)|set(st)); Ds=set(D); PR=derive(set(A),set(st),L)[0]; anc={}
    def an(v):
        if v in st: return frozenset([v])
        if v not in anc: a,b=PR[v]; anc[v]=frozenset([v])|an(a)|an(b)
        return anc[v]
    cand=collections.defaultdict(list)
    for i,a in enumerate(D):
        for b in D[i:]:
            for c in (a+b,b-a,a*b,(b//a if b%a==0 else 0)):
                if 1<c<=L and c not in Ds and len(cand[c])<3: cand[c].append((a,b))
    links=collections.defaultdict(list); X=[x for x in D if x not in st]
    for x in X:
        for y in D:
            if y==x: continue
            for c in (x-y,x+y,y-x,(x//y if x%y==0 else 0),x*y,(y//x if y%x==0 else 0)):
                if c in cand: links[c].append((x,y))
    U={}
    for c,ab in cand.items():
        best=(0,0)
        for a,b in ab:
            bad=an(a)|an(b); xs={x for x,y in links[c] if x not in bad and x not in an(y)}
            best=max(best,(len(xs),sum(1 for x in xs if x in tg)))
        U[c]=best
    return U
print('pair puzzle | candidates, with 1+ / 2+ / 3+ uses | seeds that won: uses and place in the ranking | win\'s other new values: median uses | random candidates: median uses')
allh=[]; 
for pi,e in enumerate(E):
    k,fd=e[0],e[1]; t=open(S+'farm/feeds/'+fd+'.txt').read().split(); L=int(t[1]); ns=int(t[2]); st=set(int(x) for x in t[3:3+ns]); nt=int(t[3+ns]); tg=set(int(x) for x in t[4+ns:4+ns+nt]); nv=int(t[4+ns+nt]); A=[int(x) for x in t[5+ns+nt:5+ns+nt+nv]]
    U=score(A,st,tg,L); r=T.get('%d_%s'%(pi,k),[]); hit={x[1] for x in r if x[0]=='in' and x[3]<0}; lev={x[1] for x in r if x[0]=='in' and x[2]=='c' and x[3]==0}-hit; oth={x[1] for x in r if x[0]=='in'}-hit; ctl={x[1] for x in r if x[0]=='ctl'}
    us=sorted((u[0] for u in U.values()),reverse=True); n=len(us); ge=lambda m:sum(1 for u in us if u>=m)
    hs=[]
    for h in sorted(hit):
        u=U.get(h,(0,0))[0]; hs.append('%d uses, place %d-%d'%(u,sum(1 for x in us if x>u)+1,ge(u))); allh.append((u,ge(u),n))
    md=lambda s:statistics.median([U.get(v,(0,0))[0] for v in s]) if s else '-'
    print('%2d %s | %6d  %5d / %4d / %4d | %s | %s (level ones %s) | %s'%(pi,k[-4:],n,ge(1),ge(2),ge(3),'; '.join(hs) or '-',md(oth),md(lev),md(ctl)))
print('winning seeds: uses %s | candidates at or above the seed\'s score: median %s of median %s'%(sorted(h[0] for h in allh),statistics.median(h[1] for h in allh),statistics.median(h[2] for h in allh)))
