import csv,json,sys
csv.field_size_limit(10**9); rd=lambda f:{r[0]:json.loads(r[1]) for r in list(csv.reader(open(f)))[1:]}
P={r['id']:json.loads(r['starting_values']) for r in csv.DictReader(open('/Users/mz/Downloads/puzzles.csv',encoding='utf-8-sig'))}
def vs(k,p):
    r=P[k]+[None]*48; o=set()
    for op,i,j,d in p: a,b=r[i],r[j]; r[d]=a+b if op=='+' else a-b if op=='-' else a*b if op=='*' else a//b; o.add(r[d])
    return o
a,b=rd(sys.argv[1]),rd(sys.argv[2]); g={x[0]:x[2] for x in json.load(open('live/gaps.json'))}
for k in a:
    if len(b[k])<len(a[k]): x,y=vs(k,a[k]),vs(k,b[k]); print(k,len(a[k]),'->',len(b[k]),'new values',len(y-x),'known shorter length',g.get(k))
