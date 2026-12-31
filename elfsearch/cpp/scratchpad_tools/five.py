"""five.py OLD.csv NEW.csv ids.. : compare the value sets of two programs per puzzle (ops, sizes, overlap)"""
import sys,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import P,rd,replay
O=rd(sys.argv[1]); N=rd(sys.argv[2])
def info(p,prog):
    v=list(dict.fromkeys(replay(p,prog))); ops=collections.Counter(str(s)[:0] or (s[0] if isinstance(s,(list,tuple)) else str(s).split()[0]) for s in prog)
    return v,ops
for k in sys.argv[3:]:
    k='scored_'+k[-4:]; p=P[k]; t=set(p.targets); tb=max(abs(x).bit_length() for x in t)
    for name,prog in (('old',O[k]),('new',N[k])):
        v,ops=info(p,prog); vs=set(v)-set(p.start_set)
        big=sum(1 for x in vs if abs(x).bit_length()>tb); neg=sum(1 for x in vs if x<0); mx=max(abs(x).bit_length() for x in vs)
        print(k,name,'len',len(prog),'targets',len(t),'tbits',tb,'values',len(vs),'non-target',len(vs-t),'neg',neg,'bigger than targets',big,'max bits',mx,dict(ops))
    a=set(replay(p,O[k])); b=set(replay(p,N[k])); print('   shared non-target values',len((a&b)-t-set(p.start_set)),'of old',len(a-t-set(p.start_set)),'new',len(b-t-set(p.start_set)))
    print('   sample step',N[k][0],N[k][len(N[k])//2])
