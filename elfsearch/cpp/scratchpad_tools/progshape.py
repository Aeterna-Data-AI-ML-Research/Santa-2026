"""struct.py FILE.csv ids.. : how a program builds its targets (bit sizes of operands, reuse, depth)"""
import sys,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import P,rd
B=rd(sys.argv[1]); V='-v' in sys.argv
for k in [a for a in sys.argv[2:] if a!='-v']:
    k='scored_'+k[-4:]; p=P[k]; t=set(p.targets); regs=list(p.starts)+[None]*(48-len(p.starts)); par={}; use=collections.Counter(); order=[]
    for op,a,b,d in B[k]:
        x,y=regs[a],regs[b]; v={'+':x+y,'-':x-y,'*':x*y}.get(op) if op!='/' else x//y; regs[d]=v
        if v not in par: par[v]=(op,x,y); order.append(v)
        use[x]+=1; use[y]+=1
    bl=lambda v:v.bit_length(); depth={}
    for v in order: op,x,y=par[v]; depth[v]=1+max(depth.get(x,0),depth.get(y,0))
    kinds=collections.Counter(); tt=0
    for v in order:
        if v in t:
            op,x,y=par[v]; kinds[op+(' T' if x in t else ' .')+('T' if y in t else '.')]+=1; tt+=(x in t)+(y in t)
    nt=[v for v in order if v not in t]
    print(k,'len',len(B[k]),'targets',len(t),'how targets are made:',dict(kinds),'| target used as operand',sum(1 for v in t if use[v]),'| non-target values used 1x',sum(1 for v in nt if use[v]==1),'2x',sum(1 for v in nt if use[v]==2),'3x+',sum(1 for v in nt if use[v]>=3),'| max depth',max(depth.values()),'| non-target bits hist',sorted(collections.Counter(bl(v)//8*8 for v in nt).items()))
    if V:
        for v in order:
            op,x,y=par[v]; print('   %s%3d = %3d %s %3d  used %d depth %d'%('T' if v in t else ' ',bl(v),bl(x),op,bl(y),use[v],depth[v]))
