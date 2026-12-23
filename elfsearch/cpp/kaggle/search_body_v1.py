import os,sys,json,time,random,subprocess,glob,gzip,base64
from concurrent.futures import ThreadPoolExecutor
os.makedirs('elfsearch',exist_ok=True)
for f,s in FILES.items(): open(f,'w').write(s)
sys.path.insert(0,'.')
bs=[subprocess.Popen(['g++','-O3','-march=native','-std=c++20','-w',f'-DWW={w}','engine.cpp','-o',f'eng{w}']) for w in range(3,8)]+[subprocess.Popen(['g++','-O3','-march=native','-std=c++20','-w','sched.cpp','-o','sched'])]
assert all(b.wait()==0 for b in bs)
from elfsearch.core import load_puzzles,is_valid
HOURS=float(os.environ.get('HOURS',HOURS)); SCALE=float(os.environ.get('SCALE',600)); END=time.time()+3600*HOURS
P=load_puzzles(glob.glob(os.environ.get('INPUT','/kaggle/input')+'/**/puzzles.csv',recursive=True)[0])
E=json.loads(gzip.decompress(base64.b64decode(POOL))); POOL={k:[[u[i] for i in z] for z in v] for k,(b,g,u,v) in E.items()}; BEST={k:e[0] for k,e in E.items()}; GAP={k:e[1] for k,e in E.items()}
base=lambda n: SCALE*(n/100)**2      # CPU seconds for a standard run
K=sorted(POOL); W=[GAP[k]/base(BEST[k]) for k in K]; print('cpus',os.cpu_count(),'puzzles',len(K),'known gap',sum(GAP.values()),flush=True)
STAT={}; N=[0,0]
def to_prog(p,vals,secs,seed):       # annealing scheduler: order and recipes until 48 registers suffice
    t=sorted(p.targets); o=subprocess.run(['./sched',str(secs),str(seed)],input=' '.join(map(str,[p.id,p.limit,len(p.starts),*p.starts,len(t),*t,len(vals),*vals]))+'\n',capture_output=True,text=True).stdout
    if o[:1]!='P': return None
    x=o.split('|')[1].split(); q=[[x[i],*map(int,x[i+1:i+4])] for i in range(0,len(x),4)]
    return q if is_valid(p,q) else None
def job(n):
    r=random.Random(time.time_ns()+n)
    while time.time()<END-30*(SCALE>99):
        k=r.choices(K,W)[0]; p=P[k]; b=BEST[k]; v=POOL[k][0] if r.random()<.5 else r.choice(POOL[k])
        hi=r.choice((.6,1.0,1.5,2.2)); rb=r.choice((.2,.4)); pn=r.choice(('0','0','.1')); secs=max(3,min(END-time.time()-10,base(b)*r.choice((.5,1,1,2))))
        w=min(7,max(3,(len(v)+len(p.starts)+50+63)//64)); t=sorted(p.targets); inp=' '.join(map(str,[k,p.limit,len(p.starts),*p.starts,len(t),*t,len(v),*v,0]))+'\n'
        o=subprocess.run([f'./eng{w}',*map(str,(round(secs),r.randrange(10**9),hi,.1,rb,b,10,0))],input=inp,capture_output=True,text=True,env={**os.environ,'VSA_PN':pn}).stdout.split('\n')
        e=[x for x in o if x[:1]=='E']; V=sorted((x.split() for x in o if x[:1]=='V'),key=lambda x:int(x[2]))
        if not e: print('FAIL',k,w,flush=True); continue
        f=e[-1].split(); mn,end=int(f[f.index('min')+1]),int(f[f.index('end')+1]); fit=0
        for x in V[:12]:             # shortest first; every program is replayed by the referee
            c=int(x[2]); vals=list(map(int,x[3:]))
            if c>=BEST[k]: break
            q=to_prog(p,vals,30,r.randrange(1,10**6))
            if q and len(q)<BEST[k]: fit=len(q); print('WIN',k,BEST[k],len(q),'hi',hi,'rb',rb,'pn',pn,'secs',round(secs),flush=True); open('wins.jsonl','a').write(json.dumps({'id':k,'old':BEST[k],'new':len(q),'p':q})+'\n'); BEST[k]=len(q); POOL[k][0]=vals
            elif not q: open('unsched.jsonl','a').write(json.dumps({'id':k,'n':c,'best':BEST[k],'vals':vals})+'\n')
        open('runs.jsonl','a').write(json.dumps([k,b,len(v),mn,end,hi,rb,pn,round(secs),fit])+'\n')
        for key in (('hi',hi),('rb',rb),('pn',pn),('secs',round(secs/base(b),1))): a=STAT.setdefault(key,[0,0,0,0]); a[0]+=1; a[1]+=end-b; a[2]+=end==b; a[3]+=mn<b
        N[0]+=1; N[1]+=secs
        if N[0]%40==0: print(time.strftime('%H:%M'),N[0],'runs',{str(q):(x[0],round(x[1]/x[0],2),x[2],x[3]) for q,x in sorted(STAT.items(),key=str)},flush=True)
J=int(os.environ.get('JOBS',os.cpu_count()))
with ThreadPoolExecutor(J) as ex:
    for z in ex.map(job,range(J)): pass
print('END',N[0],'runs',round(N[1]/3600,1),'CPU hours. setting: (runs, mean end above best, ended at best, shorter)'); [print(q,(x[0],round(x[1]/x[0],2),x[2],x[3])) for q,x in sorted(STAT.items(),key=str)]
