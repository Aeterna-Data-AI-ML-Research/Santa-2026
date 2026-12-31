import sys,csv,json
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch')
from elfsearch.core import load_puzzles,is_valid
P=load_puzzles('/Users/mz/Downloads/puzzles.csv'); csv.field_size_limit(10**9)
r=list(csv.reader(open(sys.argv[1]))); assert r[0]==['id','program'] and len(r)==1001 and {x[0] for x in r[1:]}==set(P)
t=0
for k,s in r[1:]:
    p=json.loads(s); assert is_valid(P[k],p),k; t+=len(p)
print('VALID',t)
