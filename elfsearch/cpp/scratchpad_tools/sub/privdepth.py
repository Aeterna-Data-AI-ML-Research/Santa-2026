"""privdepth.py : per puzzle class, how many values only one target needs (values that vanish if that target were built another way).
A value is private to target x when no other target can reach it except through x. Read from the record programs in live/best.csv."""
import sys,json,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
from lns import derive
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
B=rd(S+'live/best.csv'); R=json.load(open(S+'resid.json'))
def cls(k):
    p=P[k]; b=[t.bit_length() for t in p.targets]; m=sum(b)/len(b)
    if R[k][1]:
        return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix%d'%(10*int(m//10))
H=collections.defaultdict(collections.Counter); N=collections.Counter(); L=collections.Counter(); out={}
for k in sorted(B):
    p=P[k]; order,par=derive(p,B[k]); T=[t for t in p.targets if t in par]; c=cls(k); N[c]+=1; L[c]+=len(order); pv={}
    for x in T:
        seen=set(); st=[t for t in T if t!=x]
        while st:
            z=st.pop()
            if z in seen: continue
            seen.add(z)
            for u in par[z]:
                if u in par and u!=x and u not in seen: st.append(u)
        pv[x]=len(order)-len(seen)-1          # values lost with x, x itself not counted
        H[c][min(pv[x],9)]+=1
    out[k]=pv
json.dump({k:{str(x):n for x,n in v.items()} for k,v in out.items()},open(S+'privdepth.json','w'))
print('class  puzzles  mean steps | share of targets with 0,1,2,..,9+ private values | mean')
for c in sorted(H):
    n=sum(H[c].values()); print('%-6s %4d %7.1f |'%(c,N[c],L[c]/N[c]),' '.join('%3.0f'%(100*H[c][i]/n) for i in range(10)),'| %.2f'%(sum(i*v for i,v in H[c].items())/n))
