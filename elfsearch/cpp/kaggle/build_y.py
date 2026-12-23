"""Bundle for the private search notebook: crossover engine + run log. python3 build_x.py HOURS"""
import base64,gzip,json,os,sys
H=os.path.dirname(os.path.abspath(__file__)); CPP=os.path.dirname(H); E=os.path.join(os.path.dirname(CPP),'elfsearch'); S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'
A=json.load(open(S+'pool.json')); G=[g[0] for g in json.load(open(S+'gaps.json'))]
pool={k:A[k][:7] for k in G if len(A[k])>1}
# store each puzzle as a list of all values plus index lists, which compresses well
enc={}
for k,v in pool.items():
    u=list(dict.fromkeys(x for z in v for x in z)); ix={x:i for i,x in enumerate(u)}; enc[k]=[u,[[ix[x] for x in z] for z in v]]
blob=base64.b64encode(gzip.compress(json.dumps(enc,separators=(',',':')).encode(),9,mtime=0)).decode()
best=base64.b64encode(gzip.compress(open(S+'best.csv','rb').read(),9,mtime=0)).decode() if '--best' in sys.argv else ''
files={'elfsearch/__init__.py':'','vsx.cpp':open(CPP+'/vsa.cpp').read(),'sched.cpp':open(CPP+'/sched.cpp').read(),**{f'elfsearch/{m}.py':open(f'{E}/{m}.py').read() for m in ('core','valueset','schedule')}}
src=f"FILES={files!r}\nPOOL={blob!r}\nHOURS={float(sys.argv[1])}\n"+r'''
import os,sys,json,time,random,subprocess,glob,gzip,base64
from concurrent.futures import ThreadPoolExecutor
os.makedirs('elfsearch',exist_ok=True)
for f,s in FILES.items(): open(f,'w').write(s)
sys.path.insert(0,'.')
bs=[subprocess.Popen(['g++','-O3','-march=native','-std=c++20','-w',f'-DWW={w}','vsx.cpp','-o',f'vsx{w}']) for w in range(3,8)]+[subprocess.Popen(['g++','-O3','-march=native','-std=c++20','-w','sched.cpp','-o','sched'])]
assert all(b.wait()==0 for b in bs)
from elfsearch.core import load_puzzles,is_valid
HOURS=float(os.environ.get('HOURS',HOURS)); END=time.time()+3600*HOURS
P=load_puzzles(glob.glob(os.environ.get('INPUT','/kaggle/input')+'/**/puzzles.csv',recursive=True)[0])
POOL={k:[[u[i] for i in z] for z in v] for k,(u,v) in json.loads(gzip.decompress(base64.b64decode(POOL))).items()}
BEST={k:min(map(len,v)) for k,v in POOL.items()}; K=sorted(POOL); print('cpus',os.cpu_count(),'puzzles',len(K),'total',sum(BEST.values()),flush=True)
STAT={}
def to_prog(p,vals,secs,seed):   # annealing scheduler: order and recipes until 48 registers suffice
    t=sorted(p.targets); o=subprocess.run(['./sched',str(secs),str(seed)],input=' '.join(map(str,[p.id,p.limit,len(p.starts),*p.starts,len(t),*t,len(vals),*vals]))+'\n',capture_output=True,text=True).stdout
    if o[:1]!='P': return None
    x=o.split('|')[1].split(); q=[[x[i],*map(int,x[i+1:i+4])] for i in range(0,len(x),4)]
    return q if is_valid(p,q) else None
def job(n):
    r=random.Random(time.time_ns()+n)
    while time.time()<END-20:
        k=r.choice(K); p=P[k]; v=r.choice(POOL[k]); b=BEST[k]; hi=r.choice((.25,.5,1.0,2.0)); px=r.choice((0,.3)); secs=min(END-time.time()-10,r.choice((60,180,180,400)))
        pl=sorted({x for z in POOL[k] for x in z}-set(v)); w=(len(v)+len(p.starts)+50+63)//64; w=min(7,max(3,w)); t=sorted(p.targets)
        inp=' '.join(map(str,[k,p.limit,len(p.starts),*p.starts,len(t),*t,len(v),*v,len(pl),*pl]))+'\n'
        o=subprocess.run([f'./vsx{w}',*map(str,(round(secs),r.randrange(10**9),hi,.15,r.choice((.1,.25)),b+1,10,px))],input=inp,capture_output=True,text=True).stdout.split('\n')
        e=[x for x in o if x[:1]=='E']; V=[x.split() for x in o if x[:1]=='V']
        if not e: print('FAIL',k,w,flush=True); continue
        f=e[-1].split(); mn=int(f[f.index('min')+1]); sched=[]; done=False
        for x in sorted(V,key=lambda x:int(x[2]))[:12]:   # shortest first
            c=int(x[2]); vals=list(map(int,x[3:]))
            if c>b or (c==b and (done or len(sched)>=3)): break
            q=to_prog(p,vals,3 if c==b else 20,r.randrange(1,10**6)); ok=bool(q); sched.append((c,len(q) if ok else 0)); done|=ok
            if ok and len(q)<BEST[k]: print('WIN',k,BEST[k],len(q),'hi',hi,'px',px,'secs',round(secs),flush=True); open('wins.jsonl','a').write(json.dumps({'id':k,'old':BEST[k],'new':len(q),'p':q})+'\n'); BEST[k]=len(q)
            if c<b and not ok: open('unsched.jsonl','a').write(json.dumps({'id':k,'n':c,'best':b,'vals':vals})+'\n')
            if ok: open('sets.jsonl','a').write(json.dumps({'id':k,'n':len(q),'vals':vals})+'\n')
        open('runs.jsonl','a').write(json.dumps([k,b,len(v),mn,hi,px,round(secs),sched])+'\n')
        a=STAT.setdefault((hi,px),[0,0,0,0]); a[0]+=1; a[1]+=mn-b; a[2]+=mn==b; a[3]+=mn<b
        N=sum(x[0] for x in STAT.values())
        if N%60==0: print(time.strftime('%H:%M'),N,{str(q):(x[0],round(x[1]/x[0],2),x[2],x[3]) for q,x in sorted(STAT.items())},flush=True)
J=int(os.environ.get('JOBS',os.cpu_count()))
with ThreadPoolExecutor(J) as ex: list(ex.map(job,range(J)))
print('END',{str(q):(x[0],round(x[1]/x[0],2),x[2],x[3]) for q,x in sorted(STAT.items())})
'''
open(H+'/run_y.py','w').write(src); print('bytes',len(src),'puzzles',len(pool),'blob',len(blob))
