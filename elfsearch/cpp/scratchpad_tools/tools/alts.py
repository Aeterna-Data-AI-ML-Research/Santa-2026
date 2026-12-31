"""Collect distinct near-best programs (<= best+3) for gap puzzles, from all downloaded files."""
import sys,json,os,re
sys.path.insert(0,'tools'); import merge as M
import csv
best={r[0]:len(json.loads(r[1])) for r in list(csv.reader(open('live/best.csv')))[1:]}
gap=[g[0] for g in json.load(open('live/gaps.json'))]; G=set(gap); alt={k:{} for k in gap}
fs=[]
for root in ('p22','poll'):
    for d,_,ff in os.walk(root): fs+=[os.path.join(d,f) for f in ff if not f.startswith('._') and re.search(r'\.(csv|json|jsonl)$',f) and 2e4<os.path.getsize(os.path.join(d,f))<6e7]
seen=set()
for f in fs:
    sig=(os.path.basename(f),os.path.getsize(f))
    if sig in seen: continue
    seen.add(sig)
    try: it=list(M.from_text(f,open(f,errors='ignore').read()))
    except Exception: continue
    for k,p in it:
        if k in G and len(p)<=best[k]+3:
            key=json.dumps(p)
            if key not in alt[k] and M.ok(k,p):
                r=list(M.PZ[k][0])+[None]*48; vs=[]
                for op,i,j,d in p:
                    a,b=r[i],r[j]; r[d]=a+b if op=='+' else a-b if op=='-' else a*b if op=='*' else a//b; vs.append(r[d])
                alt[k][key]=(p,frozenset(vs))
out={}
for k in gap:
    L=sorted(alt[k].values(),key=lambda t:len(t[0])); keep=[]
    for p,v in L:
        if all(len(v&w)/len(v|w)<0.75 for _,w in keep): keep.append((p,v))
    out[k]=[p for p,_ in keep]
json.dump(out,open('live/alts.json','w'))
print('files',len(seen),{k:[len(p) for p in out[k]] for k in gap if best[k]<=128})
print('puzzles with 2+ distinct',sum(len(v)>1 for v in out.values()))
