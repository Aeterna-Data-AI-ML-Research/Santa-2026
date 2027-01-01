import os,sys,json,time,random,subprocess,glob,gzip,base64,threading
from concurrent.futures import ThreadPoolExecutor
os.makedirs('elfsearch',exist_ok=True)
for f,s in FILES.items(): open(f,'w').write(s)
sys.path.insert(0,'.')
bs=[subprocess.Popen([os.environ.get('CXX','g++'),'-O3','-march=native','-std=c++20','-w',f'-DWW={w}','engine.cpp','-o',f'eng{w}']) for w in range(3,8)]+[subprocess.Popen([os.environ.get('CXX','g++'),'-O3','-march=native','-std=c++20','-w','sched.cpp','-o','sched'])]
assert all(b.wait()==0 for b in bs)
from elfsearch.core import load_puzzles,is_valid
HOURS=float(os.environ.get('HOURS',HOURS)); SCALE=float(os.environ.get('SCALE',600)); END=time.time()+3600*HOURS
P=load_puzzles(glob.glob(os.environ.get('INPUT','/kaggle/input')+'/**/puzzles.csv',recursive=True)[0])
E=json.loads(gzip.decompress(base64.b64decode(POOL))); POOL={k:[[u[i] for i in z] for z in v] for k,(b,g,u,v,m,sw,kn) in E.items()}; SW={k:e[5] for k,e in E.items()}; KNOWN={k:e[6] for k,e in E.items()}; NEAR={k:e[4] for k,e in E.items()}; BEST={k:e[0] for k,e in E.items()}; GAP={k:e[1] for k,e in E.items()}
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
QUEUE=[]; WON=set(); FOLLOW=int(os.environ.get('FOLLOW',3)); LOCK=threading.Lock(); HIS=float(os.environ.get('HIS',HIS)); LOS=float(os.environ.get('LOS',LOS))
def report(k,vals,tag):              # schedule and referee a shorter value set, then print the program at once
    p=P[k]
    if len(vals)>=BEST[k]: return
    q=to_prog(p,vals,60,random.randrange(1,10**6))
    if q and len(q)<BEST[k]:
        with LOCK:
            print('WIN',k,BEST[k],len(q),tag,flush=True); print('PROGRAM',json.dumps({'id':k,'old':BEST[k],'new':len(q),'p':q},separators=(',',':')),flush=True); BEST[k]=len(q)
            if FOLLOW>0:      # 30 Dec: a fresh record pays again when reheated at once (farm, 28-29 Dec: 24 shorter sets per 100 CPU h on fresh own records against 5 on records never improved): the next FOLLOW runs go to this puzzle, from the new set
                POOL[k]=[list(vals)]; WON.add(k); QUEUE[:0]=[k]*max(0,FOLLOW-QUEUE.count(k)); print('follow',k,'queued',QUEUE.count(k),flush=True)
    elif not q: print('UNFIT',json.dumps({'id':k,'n':len(vals),'best':BEST[k],'vals':vals},separators=(',',':')),flush=True)
def feed(k,v):
    p=P[k]; t=sorted(p.targets); return ' '.join(map(str,[k,p.limit,len(p.starts),*p.starts,len(t),*t,len(v),*v,0]))+'\n'
def width(k,v): return min(7,max(3,(len(v)+len(P[k].starts)+60+63)//64))
def pgo(w):                          # profile-guided build of one engine: same code, about 10% faster; the normal build stays if anything fails
    try:
        k=next(k for k in ORDER if width(k,POOL[k][0])==w); d=f'pgo{w}'; os.makedirs(d,exist_ok=True); cc=[os.environ.get('CXX','g++'),'-O3','-march=native','-std=c++20','-w',f'-DWW={w}','../engine.cpp','-o','eng']; dn=dict(cwd=d,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        assert subprocess.run(cc+['-fprofile-generate'],**dn).returncode==0
        arg=['./eng',os.environ.get('PGOS','60'),'1','3','.2','.8',str(BEST[k]),'10','0']; e={**os.environ,**OPT}; subprocess.run(arg,input=feed(k,POOL[k][0]),env=e,**dn)
        assert subprocess.run(cc+['-fprofile-use','-fprofile-partial-training'],**dn).returncode==0
        det={**e,'VSA_DET':'1','VSA_TR':'0'}; det.pop('VSA_TR'); T=[]
        for x in ('../eng%d'%w,'./eng'):
            t=os.times(); o=subprocess.run([x,'1.5','5','3','.2','.8',str(BEST[k]),'10','0'],input=feed(k,POOL[k][0]),env=det,**dn).stdout; u=os.times(); assert '\nE ' in '\n'+o; T.append((time.time(),o))
        os.replace(d+'/eng',f'eng{w}'); print('pgo',w,'same result' if T[0][1]==T[1][1] else 'result differs',flush=True)
    except Exception as x: print('pgo',w,'not used',type(x).__name__,flush=True)
def slow(n):                         # one slow cooling run from scratch per core
    r=random.Random(time.time_ns()+n)
    while True:
        with LOCK:
            if not QUEUE: return
            k=QUEUE.pop(0); fu=k in WON
        left=END-time.time()-240*(SCALE>99); secs=left if RUNS<=1 else min(left,3600*HOURS/RUNS-60*(SCALE>99))
        if secs<(.55*(3600*HOURS/RUNS-60) if SCALE>99 else 2): return
        b=BEST[k]; v=r.choice(POOL[k]); w=width(k,v); t0=time.time()
        inp=feed(k,v)
        q=subprocess.Popen([f'./eng{w}',str(round(secs*CPUF)),str(r.randrange(10**9)),str(HIS),str(LOS),'.8',str(b),'10','0'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,env={**os.environ,**OPT,**({'VSA_SCAP':str(SCAPS[k])} if k in SCAPS else {})})
        q.stdin.write(inp); q.stdin.close(); s0=None; tr=[]; stop=''; won=False; ev=0
        for l in q.stdout:
            a=l.split()
            if l[:2]=='W ': print('WAT',l.strip(),'start',b,'after %.0f s of %d'%(time.time()-t0,round(secs)),flush=True); continue   # 1 Jan: when in the run a shorter set appeared (temperature, fraction)
            if l[:2]=='V ' and int(a[2])<BEST[k]: won=True; report(k,list(map(int,a[3:])),f'slow {round(secs)} s')
            elif l[:3]=='TR ':
                tr.append((float(a[2]),float(a[8])-b)); d=tr[-1][1]
                if not won and not stop and ((len(tr)==8 and d>A40) or (len(tr)==12 and d>A60)): stop='stopped at %d%% %+.1f'%(5*len(tr),d); q.terminate()   # far above the record at 40% or 60% of the time: the end is predictable (correlation .65 and .84), so the time goes to the next puzzle
                if len(tr)%4==0: print('trace',k,b,'s %.2f above record %+.1f'%tr[-1],'at %.2f h'%((time.time()-t0)/3600),flush=True)
            elif l[:2]=='S ': s0=(int(a[2]),list(map(int,a[3:])))
            elif l[:2]=='E ' and ' ev ' in l: ev=int(l.split(' ev ')[1].split()[0])      # 30 Dec: search steps of the run, to compare Kaggle's speed with the home machines
            elif l[:3]=='LA ': print('la',k,l.strip(),flush=True)
            elif l[:3] in ('DP ','DW ','DQ '): print('dp',k,l.strip(),flush=True)
        q.wait(); m=s0[0] if s0 else 999
        if stop: print('run',k,b,stop,'wall',round(time.time()-t0),flush=True); continue
        print('runf' if fu else 'run',k,b,'slow single up',OPT['VSA_UP'],2,1,'start',len(v),'unit',round(secs/20),'ms 50 hi',HIS,'lengths',[m],'min',m,'ev',ev,'wall',round(time.time()-t0),flush=True)
        if s0 and m<=b+6: print('END_SET',json.dumps({'id':k,'n':m,'vals':s0[1]},separators=(',',':')),flush=True)
OPT={'VSA_NM':'600','VSA_STAGE':'1','VSA_MS':'50','VSA_RL':'0','VSA_UP':'.6','VSA_PW':'2','VSA_CY':'1','VSA_TR':'1',**XOPT}
SCAPS=OPT.pop('SCAPS',{})   # 29 Dec: per-puzzle cap on the number of values of up to 20 bits (engine option VSA_SCAP), for the base-economy test
A40=float(os.environ.get('A40',OPT.pop('A40',14.5))); A60=float(os.environ.get('A60',OPT.pop('A60',6))); QUEUE+=ORDER; print('queue',QUEUE,'cores',J,flush=True)
CPUF=float(os.environ.get('CPUF',.97))   # the engine counts CPU time; keep a margin for shared cores
if os.environ.get('PGO'):
  with ThreadPoolExecutor(J) as ex: list(ex.map(pgo,sorted({width(k,POOL[k][0]) for k in ORDER})))
with ThreadPoolExecutor(J) as ex: list(ex.map(slow,range(J)))
print('END',round((time.time()-END)/3600+HOURS,2),'hours')
