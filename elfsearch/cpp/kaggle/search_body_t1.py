import lzma,os,sys,json,time,random,subprocess,glob,gzip,base64
from concurrent.futures import ThreadPoolExecutor
os.makedirs('elfsearch',exist_ok=True)
for f,s in FILES.items(): open(f,'w').write(s)
sys.path.insert(0,'.')
bs=[subprocess.Popen(['g++','-O3','-march=native','-std=c++20','-w',f'-DWW={w}','engine.cpp','-o',f'eng{w}']) for w in range(3,8)]+[subprocess.Popen(['g++','-O3','-march=native','-std=c++20','-w','sched.cpp','-o','sched'])]
assert all(b.wait()==0 for b in bs)
from elfsearch.core import load_puzzles,is_valid
HOURS=float(os.environ.get('HOURS',HOURS)); SCALE=float(os.environ.get('SCALE',600)); END=min(time.time()+3600*HOURS,float(os.environ.get('LAST',LAST)))
print('cpus',os.cpu_count(),'usable',len(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else '',time.strftime('%H:%M'),flush=True)
if os.cpu_count()<int(os.environ.get('MINCPU',32)) or END-time.time()<20: print('machine too small or too late, stopping'); sys.exit(0)
P=load_puzzles(glob.glob(os.environ.get('INPUT','/kaggle/input')+'/**/puzzles.csv',recursive=True)[0])
E=json.loads(lzma.decompress(base64.b85decode(POOL))); POOL={k:[[x for i,x in enumerate(u) if int(z,16)>>i&1] for z in v] for k,(b,g,u,v,m,sw,kn) in E.items()}; SW={k:e[5] for k,e in E.items()}; KNOWN={k:e[6] for k,e in E.items()}; NEAR={k:e[4] for k,e in E.items()}; BEST={k:e[0] for k,e in E.items()}; GAP={k:e[1] for k,e in E.items()}
base=lambda n: SCALE*(n/100)**2      # CPU seconds for a standard run
K=sorted(POOL); W=[GAP[k]/base(BEST[k]) for k in K]; print('cpus',os.cpu_count(),'puzzles',len(K),'known gap',sum(GAP.values()),flush=True)
STAT={}; N=[0,0]
def to_prog(p,vals,secs,seed):       # annealing scheduler: order and recipes until 48 registers suffice
    t=sorted(p.targets); o=subprocess.run(['./sched',str(secs),str(seed)],input=' '.join(map(str,[p.id,p.limit,len(p.starts),*p.starts,len(t),*t,len(vals),*vals]))+'\n',capture_output=True,text=True).stdout
    if o[:1]!='P': return None
    x=o.split('|')[1].split(); q=[[x[i],*map(int,x[i+1:i+4])] for i in range(0,len(x),4)]
    return q if is_valid(p,q) else None
FRESH={}; F={}; NEAREST={}; J=int(os.environ.get('JOBS',os.cpu_count())); pool=ThreadPoolExecutor(J)
PLANS={'8-6-3':((8,3,1),(6,1,1),(3,1,2)),'4-4-2':((4,1,2),(4,1,2),(2,1,2)),'12-4-2':((12,2,.5),(4,1,1.5),(2,1,4)),'single':((1,1,20),)}   # (runs, kept, units of time); 20 units in all
def anneal(k,v,secs,hi,up,pw,cy,tag,ms=0):   # one annealing run; returns (shortest length seen, that value set)
    r=random.Random(time.time_ns()); p=P[k]; b=BEST[k]; secs=max(2,min(END-time.time()-10,secs)); w=min(7,max(3,(len(v)+len(p.starts)+60+63)//64)); t=sorted(p.targets)
    if END-time.time()<20*(SCALE>99): return len(v),v
    inp=' '.join(map(str,[k,p.limit,len(p.starts),*p.starts,len(t),*t,len(v),*v,0]))+'\n'
    o=subprocess.run([f'./eng{w}',*map(str,(round(secs),r.randrange(10**9),hi,.08,.8,b,10,0))],input=inp,capture_output=True,text=True,env={**os.environ,'VSA_NM':'600','VSA_STAGE':'1','VSA_MS':str(ms),'VSA_UP':str(up),'VSA_PW':str(pw),'VSA_CY':str(cy)}).stdout.split('\n')
    e=[x for x in o if x[:1]=='E']; V=sorted((x.split() for x in o if x[:1]=='V'),key=lambda x:int(x[2])); Z=[x.split() for x in o if x[:2]=='S ']
    if not e: print('FAIL',k,w,flush=True); return len(v),v
    f=e[-1].split(); mn=int(f[f.index('min')+1])
    for x in V[:12]:             # shortest first; every program is replayed by the referee
        c=int(x[2]); vals=list(map(int,x[3:]))
        if c>=BEST[k]: break
        q=to_prog(p,vals,30,r.randrange(1,10**6))
        if q and len(q)<BEST[k]: print('WIN',k,BEST[k],len(q),tag,'secs',round(secs),flush=True); print('PROGRAM',json.dumps({'id':k,'old':BEST[k],'new':len(q),'p':q},separators=(',',':')),flush=True); open('wins.jsonl','a').write(json.dumps({'id':k,'old':BEST[k],'new':len(q),'p':q})+'\n'); BEST[k]=len(q); POOL[k][0]=vals
        elif not q: print('UNFIT',json.dumps({'id':k,'n':c,'best':BEST[k],'vals':vals},separators=(',',':')),flush=True); open('unsched.jsonl','a').write(json.dumps({'id':k,'n':c,'best':BEST[k],'vals':vals})+'\n')
    N[1]+=secs
    return (int(Z[-1][2]),list(map(int,Z[-1][3:]))) if Z else (mn,v)
def tournament(n):                   # many short runs from unrelated programs, only the shortest continue
    r=random.Random(time.time_ns()+n)
    while time.time()<END-30*(SCALE>99):
        k=r.choices(K,[w if BEST[q]>KNOWN[q] else .2*w for q,w in zip(K,W)])[0]; b=BEST[k]; m=NEAR[k]; rough=POOL[k][m:]+[x[1] for x in FRESH.get(k,[])]; sw=SW[k]+[sum(SW[k])/6+.05]*len(FRESH.get(k,[])); kind='rough' if rough and r.random()<.98 else 'best'; src=rough if kind=='rough' else POOL[k][:m]; sw=sw if kind=='rough' else [1]*m
        name='single'; up,pw,cy=r.choice(((.05,0,1),(.1,0,1),(.15,1,3),(.3,2,1),(.3,2,3),(.4,2,2))); u=base(b)*r.choice((.05,.05,.075)); ms=r.choice((0,50)); pop=None; hist=[]; t0=time.time()
        for runs,keep,units in PLANS[name]:
            S0=r.choices(src,sw,k=runs) if pop is None else [pop[j%len(pop)][1] for j in range(runs)]
            pop=sorted(pool.map(lambda v: anneal(k,v,u*units,r.choice((.3,.6)),up,pw,cy,f'{kind} {name} {up}/{pw}/{cy} start {len(v)} ms {ms}',ms),S0),key=lambda x:x[0])[:keep]; hist.append(pop[0][0])
        if kind=='rough' and pop[0][0]<len(S0[0]): FRESH[k]=sorted([*FRESH.get(k,[]),pop[0]],key=lambda x:x[0])[:3]; print('END_SET',json.dumps({'id':k,'n':pop[0][0],'vals':pop[0][1]},separators=(',',':')),flush=True) if pop[0][0]<=b+4 else None
        e=min(hist)-b; N[0]+=1
        if kind=='rough': NEAREST[k]=min(e,NEAREST.get(k,99)); x=NEAREST[k]; pass   # more time for puzzles whose record is within reach
        print('run',k,b,kind,name,'up',up,pw,cy,'start',len(S0[0]),'unit',round(u),'ms',ms,'lengths',hist,'min',min(hist),'wall',round(time.time()-t0),flush=True); open('runs.jsonl','a').write(json.dumps([k,b,kind,name,up,pw,cy,round(u),hist])+'\n')
        for key in (('start',kind),('remainder search/'+kind,ms),('up/'+kind,f'{up}/{pw}/{cy}'),('unit/'+kind,round(u/base(b),2))): a=STAT.setdefault(key,[0,0,0,0]); a[0]+=1; a[1]+=e; a[2]+=e<=0; a[3]+=e<0
        if N[0]%10==0: print(time.strftime('%H:%M'),N[0],'tournaments',round(N[1]/3600,1),'CPU hours',{str(q):(x[0],round(x[1]/x[0],2),x[2],x[3]) for q,x in sorted(STAT.items(),key=str)},flush=True)
with ThreadPoolExecutor(J) as ex:
    for z in ex.map(tournament,range(J)): pass
print('END',N[0],'tournaments',round(N[1]/3600,1),'CPU hours. setting: (tournaments, mean shortest above best, reached best, shorter)'); [print(q,(x[0],round(x[1]/x[0],2),x[2],x[3])) for q,x in sorted(STAT.items(),key=str)]
