"""dag.py FILE id [minbits] : the values of minbits+ bits of a record in program order, each with how it is built and how often it is used."""
import sys,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
from lns import derive
B=rd(sys.argv[1]); k='scored_'+sys.argv[2]; p=P[k]; mb=int(sys.argv[3]) if len(sys.argv)>3 else 45
order,par=derive(p,B[k]); T=set(p.targets); fan=collections.Counter(); nm={}
for z in order:
    for u in set(par[z]): fan[u]+=1
def op(z,a,b): return '+' if a+b==z else '-' if abs(a-b)==z else '*' if a*b==z else '/'
i=0
for z in order:
    if z.bit_length()>=mb: i+=1; nm[z]=('T' if z in T else 'n')+str(i)
def w(u): return nm.get(u) or ('t' if u in T else 'k')+'%db'%u.bit_length()+('' if u in par else 's')
for z in order:
    if z not in nm: continue
    a,b=par[z]; o=op(z,a,b)
    if o=='-' and a<b: a,b=b,a
    print('%-4s %2db x%d = %s %s %s'%(nm[z],z.bit_length(),fan[z],w(a),o,w(b)))
