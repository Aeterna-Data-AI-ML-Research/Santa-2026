import csv,json,glob,sys,os
csv.field_size_limit(10**9)
best={r[0]:len(json.loads(r[1])) for r in list(csv.reader(open('live/best.csv')))[1:]}
mn={}
for f in sorted(glob.glob('len2[23]/*/*.csv')):
    if '/._' in f: continue
    d={}
    for row in csv.reader(open(f)):
        i=[c for c in row if c in best]; n=[c for c in row if c not in best and c.strip().isdigit()]
        if i and n: d[i[0]]=int(n[0])
    if len(d)<900: print('skip',f,len(d)); continue
    s=sum(max(0,best[k]-v) for k,v in d.items()); print(f, 'total',sum(d.values()),'shorter on',sum(v<best[k] for k,v in d.items()),'sum',s)
    for k,v in d.items():
        if k not in mn or v<mn[k][0]: mn[k]=(v,1,f.split('/')[1])
        elif v==mn[k][0]: mn[k]=(v,mn[k][1]+1,mn[k][2])
g=sorted(((best[k]-v[0],k,best[k],v) for k,v in mn.items() if v[0]<best[k]),reverse=True)
print('gap puzzles',len(g),'sum',sum(x[0] for x in g)); print(g[:12])
json.dump([(k,b,v[0]) for _,k,b,v in g],open('live/gaps.json','w'))
