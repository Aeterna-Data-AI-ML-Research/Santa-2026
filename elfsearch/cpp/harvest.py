"""harvest.py OUT.jsonl DIR... : distinct value sets close to the record from public program files on disk -> start pool for our own search
(programs only from the credited public datasets; nothing is executed). One line per set: {id, n, vals, src}"""
import sys,os,json,hashlib,csv
import multiprocessing as mp; Pool=mp.get_context("fork").Pool
S=os.environ.get('SCR','/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'); csv.field_size_limit(10**9)
sys.path.insert(0,'.')
from run_vsa import rd,P
B=rd(S+'live/best.csv'); LEN={k:len(v) for k,v in B.items()}
def progs(f):
    if f.endswith('.csv'):
        with open(f,encoding='utf-8-sig',errors='replace') as h:
            for r in csv.reader(h):
                k=next((c for c in r if c in P),None)
                if k:
                    for c in r:
                        if c[:2]=='[[' : yield k,c
    else:
        t=open(f,encoding='utf-8',errors='replace').read()
        def walk(o,k=None):
            if isinstance(o,dict):
                q=o.get('id') or o.get('puzzle_id') or o.get('pid'); q=q if isinstance(q,str) and q in P else k
                for a,b in o.items(): yield from walk(b,a if a in P else q)
            elif isinstance(o,list):
                if o and isinstance(o[0],list) and len(o[0])==4 and isinstance(o[0][0],str):
                    if k: yield k,o
                else:
                    for x in o: yield from walk(x,k)
            elif isinstance(o,str) and o[:2]=='[[' and k: yield k,o
        try: docs=[json.loads(t)]
        except ValueError:
            docs=[]
            for l in t.split('\n'):
                try: docs.append(json.loads(l))
                except ValueError: pass
        for d in docs: yield from walk(d)
def run(p,prog):
    r=list(p.starts)+[None]*(48-len(p.starts)); out=set()
    try:
        for op,a,b,d in prog:
            x,y=r[a],r[b]
            if op=='+': v=x+y
            elif op=='-': v=x-y
            elif op=='*': v=x*y
            else:
                v,m=divmod(x,y)
                if m: return None
            if not 0<v<=p.limit: return None
            r[d]=v; out.add(v)
    except Exception: return None
    out-=p.start_set; return out if set(p.targets)<=out|p.start_set else None
SEEN=set()   # per worker: the same program text is replayed once
def do(f):
    res={}
    try:
        for k,c in progs(f):
            n=LEN[k]
            if isinstance(c,str):
                if c.count('],')+1>1.06*n+3: continue
                h=(k,hash(c))
                if h in SEEN: continue
                SEEN.add(h); o=json.loads(c)
            else: o=c
            if len(o)>1.06*n+3: continue
            v=run(P[k],o)
            if v: res[(k,hashlib.md5(repr(sorted(v)).encode()).hexdigest())]=(len(v),sorted(v))
    except Exception as e: print('skip',f[-60:],repr(e)[:60],flush=True)
    return f,res
if __name__=='__main__':
    files={}
    for d in sys.argv[2:]:
        for r,_,fs in os.walk(d):
            for x in fs:
                if x[:2]!='._' and x.rsplit('.',1)[-1] in('csv','json','jsonl') and os.path.getsize(r+'/'+x)>3000: files.setdefault((x,os.path.getsize(r+'/'+x)),r+'/'+x)
    allv={}
    with Pool(3) as pool:
        for f,res in pool.imap_unordered(do,sorted(files.values(),key=os.path.getsize,reverse=True)):
            for q,v in res.items(): allv.setdefault(q,v)
    with open(sys.argv[1]+'.tmp','w') as h:
        for (k,_),(n,v) in allv.items(): h.write(json.dumps({'id':k,'n':n,'vals':v})+'\n')
    os.replace(sys.argv[1]+'.tmp',sys.argv[1]); print(len(files),'files',len(allv),'sets',len({k for k,_ in allv}),'puzzles; shorter than record:',[(k,n,LEN[k]) for (k,_),(n,v) in allv.items() if n<LEN[k]][:10])
