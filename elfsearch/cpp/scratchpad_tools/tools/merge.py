"""Scan files for programs, referee anything shorter than current best, write merged CSV.
usage: merge.py OUT.csv BASE.csv PATH..."""
import sys,csv,json,os,gzip,zipfile,io,re
from multiprocessing import Pool
from collections import defaultdict
csv.field_size_limit(10**9)
PZ={r['id']:(json.loads(r['starting_values']),set(json.loads(r['targets'])),int(r['value_limit']),int(r['registers'])) for r in csv.DictReader(open('/Users/mz/Downloads/puzzles.csv',encoding='utf-8-sig'))}
def ok(pid,prog):
    st,tg,lim,n=PZ[pid]
    try:
        if not isinstance(prog,list) or len(prog)>4096: return False
        r=st+[None]*(n-len(st)); left=set(tg)-set(st)
        for ins in prog:
            op,i,j,d=ins
            for x in (i,j,d):
                if type(x) is not int or not 0<=x<n: return False
            a,b=r[i],r[j]
            if a is None or b is None: return False
            if op=='+': v=a+b
            elif op=='-': v=a-b
            elif op=='*': v=a*b
            elif op=='/':
                if a%b: return False
                v=a//b
            else: return False
            if not 0<v<=lim: return False
            r[d]=v; left.discard(v)
        return not left
    except Exception: return False
def progs(o):
    """yield (pid, program) from any nested json"""
    if isinstance(o,dict):
        pid=o.get('id') or o.get('puzzle_id') or o.get('pid') or o.get('puzzle')
        if isinstance(pid,str) and pid in PZ:
            for v in o.values():
                p=asprog(v)
                if p: yield pid,p
        for k,v in o.items():
            if k in PZ:
                p=asprog(v)
                if p: yield k,p
                elif isinstance(v,(dict,list)):
                    for q in deep(v): yield k,q
            elif isinstance(v,(dict,list)): yield from progs(v)
    elif isinstance(o,list):
        if len(o)>1 and isinstance(o[0],str) and o[0] in PZ:
            for v in o[1:]:
                p=asprog(v)
                if p: yield o[0],p
        for v in o:
            if isinstance(v,(dict,list)): yield from progs(v)
def deep(v):
    p=asprog(v)
    if p: yield p; return
    if isinstance(v,(dict,list)):
        for w in (v.values() if isinstance(v,dict) else v):
            if isinstance(w,(dict,list,str)): yield from deep(w)
def asprog(v):
    if isinstance(v,str):
        if not v.startswith('[['): return None
        try: v=json.loads(v)
        except Exception: return None
    if isinstance(v,list) and v and isinstance(v[0],list) and len(v[0])==4 and v[0][0] in ('+','-','*','/'): return v
def from_text(name,txt):
    ln=name.lower()
    if ln.endswith('.csv'):
        for row in csv.reader(io.StringIO(txt)):
            ids=[c for c in row if c in PZ]
            if ids:
                for c in row:
                    if c.startswith('[['):
                        p=asprog(c)
                        if p: yield ids[0],p
    elif ln.endswith(('.jsonl','.ndjson')):
        for l in txt.splitlines():
            try: yield from progs(json.loads(l))
            except Exception: pass
    else:
        try: yield from progs(json.loads(txt)); return
        except Exception: pass
        if 'scored_' in txt and '[["' in txt:
            for m in re.finditer(r'(scored_\d{4})[^\[\n]{0,80}(\[\[.*?\]\])',txt):
                p=asprog(m.group(2).replace('\\"','"').replace("'",'"'))
                if p: yield m.group(1),p
def scan(a):
    f,blen=a; best={}; n=0
    m=re.search(r'(scored_\d{4})',os.path.basename(f))
    def take(it):
        nonlocal n
        for pid,p in it:
            n+=1
            c=best.get(pid)
            if len(p)<(len(c) if c else blen[pid]) and ok(pid,p): best[pid]=p
    try:
        lf=f.lower()
        if lf.endswith('.zip'):
            z=zipfile.ZipFile(f)
            for i in z.infolist():
                if i.file_size<3e8 and re.search(r'\.(csv|json|jsonl|txt)$',i.filename.lower()): take(from_text(i.filename,z.read(i).decode('utf-8','ignore')))
        elif lf.endswith('.gz'):
            take(from_text(f[:-3],gzip.open(f).read(3*10**8).decode('utf-8','ignore')))
        else:
            txt=open(f,encoding='utf-8',errors='ignore').read()
            take(from_text(f,txt))
            if m and lf.endswith('.json') and not n:
                try: take((m.group(1),q) for q in deep(json.loads(txt)))
                except Exception: pass
    except Exception as e: return f,n,best,repr(e)[:80]
    return f,n,best,''
if __name__=='__main__':
    out,base=sys.argv[1:3]
    cur={r[0]:json.loads(r[1]) for r in csv.reader(open(base)) if r[0] in PZ}
    assert len(cur)==1000 and all(ok(k,v) for k,v in cur.items()),'base invalid'
    blen={k:len(v) for k,v in cur.items()}; b0=sum(blen.values())
    files=[]
    for p in sys.argv[3:]:
        if os.path.isfile(p): files.append(p)
        for d,_,fs in os.walk(p):
            files+=[os.path.join(d,x) for x in fs if not x.startswith('._') and re.search(r'\.(csv|json|jsonl|ndjson|gz|zip|txt|ipynb|log|py|out|prog)$',x.lower()) and os.path.getsize(os.path.join(d,x))<4e8]
    files.sort(key=lambda f:-os.path.getsize(f))
    src={}; 
    with Pool(3) as P:
        for f,n,best,e in P.imap_unordered(scan,[(f,blen) for f in files]):
            g=sum(blen[k]-len(v) for k,v in best.items())
            if n>=900 or best or e: print(f"{-g:6d} n={n:6d} {'/'.join(f.split('/')[-2:])} {e}")
            for k,v in best.items():
                if len(v)<len(cur[k]): cur[k]=v; src[k]=f
    assert all(ok(k,v) for k,v in cur.items())
    tot=sum(map(len,cur.values()))
    with open(out,'w',newline='') as h:
        w=csv.writer(h); w.writerow(['id','program'])
        for k in PZ: w.writerow([k,json.dumps(cur[k],separators=(',',':'))])
    print('BASE',b0,'-> MERGED',tot,'files',len(files))
