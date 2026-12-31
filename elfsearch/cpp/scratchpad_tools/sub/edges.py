"""edges.py ids.. : in the strong record, the operands k (below 45 bits) of every 'large = large +- k' step: targets? also in our old record? how are they built, how often used?"""
import sys,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
from lns import derive
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
N=rd(S+'live/best.csv'); O=rd(S+'live/best_before_merge_1810.csv')
for kk in sys.argv[1:]:
    k='scored_'+kk; p=P[k]; T=set(p.targets); order,par=derive(p,N[k]); oo,po=derive(p,O[k]); OV=set(oo)|set(p.starts); fan=collections.Counter()
    for z in order:
        for u in set(par[z]): fan[u]+=1
    E=collections.Counter(); priv=0
    for z in order:
        if z.bit_length()<45: continue
        a,b=par[z]
        if a+b==z or abs(a-b)==z:
            for u in (a,b):
                if u.bit_length()<45: E[u]+=1
    ks=sorted(E,key=lambda u:-u.bit_length()); bits=collections.Counter()
    for u in ks: bits['S' if u.bit_length()<=20 else 'M' if u.bit_length()<=36 else 'L']+=1
    nt=sum(1 for u in ks if u in T); st=sum(1 for u in ks if u in p.start_set); old=sum(1 for u in ks if u in OV and u not in T and u not in p.start_set); only=sum(1 for u in ks if fan[u]==E[u] and u not in T)
    print(kk,'| corrections of large values:',len(ks),'distinct,',sum(E.values()),'uses | sizes',dict(bits),'| targets',nt,'starts',st,'also in our old record',old,'| used ONLY as such a correction',only)
    print('    ',' '.join('%d%s%s'%(u.bit_length(),'t' if u in T else 'o' if u in OV else 'n','x%d'%E[u] if E[u]>1 else '') for u in ks))
