"""showprog.py ID [FILE] : a record as a list of values in program order: bits, role, how it is made, how many later instructions read it.
Roles: T = target, s = start. Operands are printed as #index(bits) of the instruction that made them (s0.. = start registers)."""
import sys,csv,json,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
k='scored_'+sys.argv[1]; f=sys.argv[2] if len(sys.argv)>2 else S+'live/best.csv'
csv.field_size_limit(10**9)
prog=[json.loads(r['program']) for r in csv.DictReader(open(f)) if r['id']==k][0]
pz=P[k]; st=list(pz.starts); tg=set(pz.targets)
reg={i:('s%d'%i,v) for i,v in enumerate(st)}; rows=[]; uses=collections.Counter(); seen={}
for n,(op,a,b,d) in enumerate(prog):
    (na,va),(nb,vb)=reg[a],reg[b]
    v=va+vb if op=='+' else va-vb if op=='-' else va*vb if op=='*' else va//vb
    uses[na]+=1; uses[nb]+=1 if nb!=na else 0
    nm='#%d'%n; rows.append([nm,v,op,na,va,nb,vb]); reg[d]=(nm,v)
bl=lambda v:v.bit_length()
print(k,'steps',len(prog),'targets',len(tg),'starts',[bl(x) for x in st])
for nm,v,op,na,va,nb,vb in rows:
    print('%-5s %2db %s uses %2d  = %s(%d) %s %s(%d)'%(nm,bl(v),'T' if v in tg else ' ',uses[nm],na,bl(va),op,nb,bl(vb)))
