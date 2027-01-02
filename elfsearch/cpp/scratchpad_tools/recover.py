import sys,json,csv,io,gzip,base64,os,re,time
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import P,is_valid
csv.field_size_limit(10**9); S='/Volumes/pics/kaggle/santa/work/'; C='/Volumes/pics/kaggle/santa/elfsearch/cpp/'
nb=json.load(open(C+'notebook/upload/notebook.ipynb')); src=''.join(nb['cells'][17]['source']); b=re.search(r"PORTFOLIO = '([^']+)'",src)[1]
R={r['id']:json.loads(r['program']) for r in csv.DictReader(io.StringIO(gzip.decompress(base64.b64decode(b)).decode()))}
print('notebook set',len(R),sum(map(len,R.values())),'all valid',all(is_valid(P[k],R[k]) for k in P)); new={}
for f in ('fit_wins.jsonl','wins.jsonl'):
    for l in open(C+f):
        try: d=json.loads(l); p=d['p']; p=json.loads(p) if isinstance(p,str) and '"' in p else (__import__('ast').literal_eval(p) if isinstance(p,str) else p)
        except Exception: continue
        if len(p)<len(R[d['id']]) and is_valid(P[d['id']],p): new[d['id']]=(len(R[d['id']]),len(p)); R[d['id']]=p
print('wins after the submission',new,'total',sum(map(len,R.values())),'valid',sum(is_valid(P[k],R[k]) for k in P))
t=S+'live/best.tmp'
with open(t,'w',newline='') as h: w=csv.writer(h); w.writerow(['id','program']); [w.writerow([k,json.dumps(R[k],separators=(',',':'))]) for k in P]
os.replace(t,S+'live/best.csv')
