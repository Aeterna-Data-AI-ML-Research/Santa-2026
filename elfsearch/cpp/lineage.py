"""lineage.py : unrelated programs close to the best (other public lineages) -> live/lineage.json {id: [[length, jaccard, values], ...]}"""
import csv,json,glob,sys
from run_vsa import *
csv.field_size_limit(10**9); S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
B=rd(S+'live/best.csv'); C={}
def add(k,v):
    v=frozenset(v); 
    if k in P: C.setdefault(k,set()).add(v)
bad=0
for f in glob.glob(S+'poll/k_xaxipirulazo*/other_lineage_entries.csv')+glob.glob(S+'poll_*/k_xaxipirulazo*/other_lineage_entries.csv'):
    for r in csv.DictReader(open(f)):
        p=json.loads(r['program'])
        if r['id'] in P and is_valid(P[r['id']],p): add(r['id'],set(replay(P[r['id']],p))-P[r['id']].start_set)
        else: bad+=1
for f in glob.glob(S+'poll*/ds_xaxipirulazo*/bank.jsonl')[-1:]:
    for l in open(f):
        r=json.loads(l); p=r.get('program'); p=json.loads(p) if isinstance(p,str) else p
        if r['id'] in P and p and r['delta_to_best']<=6 and is_valid(P[r['id']],p): add(r['id'],set(replay(P[r['id']],p))-P[r['id']].start_set)
        else: bad+=1
for k,vs in json.load(open(S+'live/pool.json')).items():
    for v in vs: add(k,set(v)-P[k].start_set)
for k,vs in json.load(open(S+'live/rough.json')).items():
    for v in vs: add(k,set(v)-P[k].start_set)
out={}
for k,vs in C.items():
    b=frozenset(replay(P[k],B[k]))-P[k].start_set; n=len(B[k]); T=set(P[k].targets); L=[]
    for v in vs:
        j=len((v&b)-T)/max(1,len((v|b)-T))
        if len(v)<=n+max(3,.04*n) and j<.6: L.append((len(v),j,v))
    L.sort(key=lambda x:(x[0]-n)+4*x[1]); keep=[]
    for l,j,v in L:                       # mutually different ones only
        if all(len((v&w)-T)/max(1,len((v|w)-T))<.7 for _,_,w in keep): keep.append((l,j,v))
        if len(keep)>=6: break
    if keep: out[k]=[[l,round(j,2),sorted(v)] for l,j,v in keep]
json.dump(out,open(S+'live/lineage.json','w')); d=[x[0]-len(B[k]) for k in out for x in out[k]]
print('invalid',bad,'puzzles',len(out),'programs',len(d),'lengths above best',{q:d.count(q) for q in sorted(set(d))})
G=json.load(open(S+'live/gaps.json')); print('gap puzzles covered',sum(g[0] in out for g in G),'of',len(G)); print([(g[0][-4:],g[1],g[2],[(x[0],x[1]) for x in out.get(g[0],[])]) for g in sorted(G,key=lambda g:g[1])[:30]])
