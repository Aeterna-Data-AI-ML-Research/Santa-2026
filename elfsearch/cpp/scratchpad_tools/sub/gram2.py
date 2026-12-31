"""gram.py : how are the values of 45+ bits built? Shapes by operand size class (S <=20 bits, M 21-36, L 37-44, X 45+), old records against the strong ones."""
import sys,collections,os; LO=int(os.environ["LO"]); HI=int(os.environ["HI"])
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
from lns import derive
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
N=rd(S+'live/best.csv'); O=rd(S+'live/best_before_merge_1810.csv')
def c(z): b=z.bit_length(); return 'S' if b<=20 else 'M' if b<=36 else 'L' if b<=44 else 'X'
def op(z,a,b):
    if a+b==z: return '+'
    if abs(a-b)==z: return '-'
    if a*b==z: return '*'
    return '/'
def gram(p,prog):
    order,par=derive(p,prog); T=set(p.targets); g=collections.Counter(); fan=collections.Counter()
    for z in order:
        for u in set(par[z]): fan[u]+=1
    for z in order:
        if not (LO<=z.bit_length()<=HI): continue
        a,b=par[z]; o=op(z,a,b); k=''.join(sorted(c(a)+c(b))); g[('T' if z in T else 'n')+' '+k[0]+o+k[1]]+=1
    xf=[fan[z] for z in order if z.bit_length()>=45 and z not in T]; tf=[fan[z] for z in order if z.bit_length()>=45 and z in T]
    return g,xf,tf
A=collections.Counter(); Bq=collections.Counter(); xa=[];xb=[];ta=[];tb=[]
ids=sys.argv[1:] or ['0335','0386','0571','0670','0849']
for kk in ids:
    k='scored_'+kk; g,x,t=gram(P[k],O[k]); A+=g; xa+=x; ta+=t; g,x,t=gram(P[k],N[k]); Bq+=g; xb+=x; tb+=t
print('shape of a value of the chosen size (T target, n not a target; operands by size)   old   strong')
for k in sorted(set(A)|set(Bq),key=lambda k:-(A[k]+Bq[k])): print('  %-10s %5d %5d'%(k,A[k],Bq[k]))
def h(x): c=collections.Counter(min(v,5) for v in x); return ' '.join('%d:%d'%(i,c[i]) for i in range(6))
print('uses of a 45+ non-target value (5 = 5+): old',h(xa),'| strong',h(xb)); print('uses of a 45+ target as an operand:        old',h(ta),'| strong',h(tb))
