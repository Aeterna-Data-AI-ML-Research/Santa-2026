"""oldsets.py : our own earlier program sets, read from the notebook copies kept in notebook/tmp* and live_v6_backup (read as data), and how many puzzles have been shortened since"""
import glob,json,re,csv,io,gzip,base64,os,time,sys
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd
csv.field_size_limit(10**9); S='/Volumes/pics/kaggle/santa/work/'; B=rd(S+'live/best.csv'); H={}
for f in glob.glob('/Volumes/pics/kaggle/santa/elfsearch/cpp/notebook/tmp*/*.ipynb'):
    if '/._' in f: continue
    try:
        s=open(f,encoding='utf-8').read(); m=re.search(r"PORTFOLIO = '([^']+)'",s)
        if not m: continue
        R={r['id']:r['program'] for r in csv.DictReader(io.StringIO(gzip.decompress(base64.b64decode(m[1])).decode()))}
        n={k:v.count('[')-1 for k,v in R.items()}; t=sum(n.values())
        if t not in H: H[t]=(f,sum(n[k]>len(B[k]) for k in n),os.path.getmtime(f),n,R)
    except Exception as e: pass
for t in sorted(H): print(t,time.strftime('%d %b %H:%M',time.localtime(H[t][2])),'shortened since',H[t][1])
G={}
for t in sorted(H):      # per puzzle every distinct earlier length above today's, the shortest first
    for k,L in H[t][3].items():
        if L>len(B[k]): G.setdefault(k,{}).setdefault(L,H[t][4][k])
json.dump({k:{str(L):json.loads(p) for L,p in v.items()} for k,v in G.items()},open(S+'oldprogs.json','w'))
import collections
print('puzzles with an earlier longer program',len(G),'programs',sum(map(len,G.values())),'gap +1..',collections.Counter(min(6,L-len(B[k])) for k,v in G.items() for L in v))
