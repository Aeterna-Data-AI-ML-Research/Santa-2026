"""Santa farm worker (runs inside the santa-worker container). Each slot asks the master for a job, runs one slow-cooling search of our annealer,
stops it early when it is far above the record (same rule as on Kaggle and the Mac), and posts the result lines back. No project files live here.
Once a minute it reports its load and the progress of its runs for the master's status page. If the master asks for it, the worker fetches a
newer worker.py, lets its running searches finish and restarts itself. The number of slots starts at SLOTS and follows the master's answer to the
minute report (never above the CPU count): more slots start at once, slots above the number pause when their run ends."""
import hashlib,json,os,subprocess,sys,threading,time
from urllib.request import Request,urlopen
MASTER=os.environ['MASTER'].rstrip('/'); NAME=os.environ.get('NAME','worker'); SLOTS=int(os.environ.get('SLOTS','1')); TOKEN=os.environ.get('TOKEN','')
HERE=os.path.dirname(os.path.abspath(__file__)); VER=hashlib.sha256(open(os.path.abspath(__file__),'rb').read()).hexdigest()[:8]
RUN={}; LOCK=threading.Lock(); UPDATE=[False]; WANT=[SLOTS]; T=[]; CL=threading.Lock(); CLK={}
def engine(eng,w):
    """an engine variant by name (test bench): its source comes from the master once and is built once per width for this machine's own processor"""
    exe=f'{HERE}/eng_{eng}_{w}'
    with CL: lk=CLK.setdefault((eng,w),threading.Lock())
    with lk:
        if os.path.exists(exe): return exe
        src=f'{HERE}/eng_{eng}.cpp'
        if not os.path.exists(src):
            with urlopen(MASTER+'/eng/'+eng+'.cpp?t='+TOKEN,timeout=60) as r: d=r.read()
            open(src+'.tmp','wb').write(d); os.replace(src+'.tmp',src)
        for fl in (['-march=native'],[]):
            if subprocess.run(['g++','-O3',*fl,'-std=c++20','-w',f'-DWW={w}',src,'-o',exe+'.tmp'],capture_output=True).returncode==0: os.replace(exe+'.tmp',exe); return exe
        raise RuntimeError('engine build failed')
def post(path,obj,tries=1):
    d=4
    for i in range(tries):
        try:
            with urlopen(Request(MASTER+path,json.dumps(dict(obj,token=TOKEN,name=NAME,ver=VER)).encode(),{'Content-Type':'application/json'}),timeout=30) as r: return json.load(r)
        except Exception as e:
            if i==tries-1: return {'wait':30,'error':str(e)[:80]}
            time.sleep(d); d=min(d*2,120)
def setslots(n):
    if not isinstance(n,int) or isinstance(n,bool) or n<1: return
    n=min(n,os.cpu_count() or n)
    if n!=WANT[0]: print('slots',WANT[0],'->',n,flush=True)
    WANT[0]=n
    while len(T)<n: T.append(threading.Thread(target=slot,args=(len(T),0),daemon=True)); T[-1].start()
def beats():
    while True:
        time.sleep(60)
        try:
            with LOCK: jobs=[dict(x,wall=int(time.time()-x['t0'])) for x in RUN.values()]
            for x in jobs: x.pop('t0',None)
            r=post('/beat',{'slots':WANT[0],'load':round(os.getloadavg()[0],1),'ncpu':os.cpu_count(),'jobs':jobs}); setslots(r.get('slots') if r else None)
        except Exception: pass
def update():
    """fetch the newer worker.py, wait for the running searches to end, restart"""
    try:
        with urlopen(MASTER+'/worker.py?t='+TOKEN,timeout=30) as r: new=r.read()
        compile(new,'worker.py','exec')
        while True:
            with LOCK:
                if not RUN: break
            time.sleep(20)
        open(os.path.abspath(__file__),'wb').write(new); print('restarting with a newer worker.py',flush=True); os.execv(sys.executable,[sys.executable,os.path.abspath(__file__)])
    except Exception as e: print('update failed',str(e)[:80],flush=True); UPDATE[0]=False
def slot(n,lag=3):
    time.sleep(lag*n)
    while True:
        if UPDATE[0] or n>=WANT[0]: time.sleep(30); continue
        j=post('/job',{'slot':n,'slots':WANT[0]})
        if j and j.get('update') and not UPDATE[0]: UPDATE[0]=True; threading.Thread(target=update,daemon=True).start(); continue
        if not j or 'feed' not in j: time.sleep(j.get('wait',30) if j else 30); continue
        b=j['best']; t0=time.time(); o=[]; c=0; stop=''
        me={'job':j['job'],'id':j['id'],'best':b,'secs':j['argv'][0],'seed':j['argv'][1],'pct':0,'above':None,'t0':t0}
        with LOCK: RUN[j['job']]=me
        try: exe=engine(str(j['eng']),int(j['w'])) if j.get('eng') else f'{HERE}/vslow{j["w"]}'
        except Exception as e:      # no engine, no run: tell the master and wait
            with LOCK: RUN.pop(j['job'],None)
            post('/result',{'job':j['job'],'id':j['id'],'best':b,'seed':j['argv'][1],'stop':'no engine','wall':0,'v':[],'s':'','tr':'','rc':-98,'x':[str(e)[:120]]},tries=3); time.sleep(60); continue
        q=subprocess.Popen(['nice','-n','10',exe]+[str(x) for x in j['argv']],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,env={**os.environ,**j['env']})
        q.stdin.write(j['feed']); q.stdin.close()
        for l in q.stdout:
            o.append(l.rstrip('\n'))
            if l[:3]=='TR ':
                c+=1; d=float(l.split()[8])-b; me['pct']=5*c; me['above']=round(d,1)
                if not stop and not any(y[:2]=='V ' and int(y.split()[2])<b for y in o) and ((c==8 and d>j['a40']) or (c==12 and d>j['a60'])): stop='stopped at %d%%, %+.1f'%(5*c,d); q.terminate()
        q.wait()
        with LOCK: RUN.pop(j['job'],None)
        v=sorted({l for l in o if l[:2]=='V ' and int(l.split()[2])<b},key=lambda l:int(l.split()[2]))[:40]
        s=[l for l in o if l[:2]=='S ']; tr=[l.split() for l in o if l[:3]=='TR ']
        r={'job':j['job'],'id':j['id'],'best':b,'seed':j['argv'][1],'stop':stop,'wall':int(time.time()-t0),'v':v,'s':s[-1] if s else '','tr':' '.join(x[2]+':'+x[8] for x in tr[::4]),'rc':q.returncode,'pool':j.get('pool',0),'x':[l[:300] for l in o if l[:3]=='LA ' or l[:2]=='E '][-2:]}
        print(time.strftime('%H:%M'),'slot',n,j['id'],b,stop or 'end',len(v),'shorter sets',flush=True)
        post('/result',r,tries=12)
print('santa worker',NAME,'slots',SLOTS,'master',MASTER,'version',VER,flush=True)
T+=[threading.Thread(target=slot,args=(n,)) for n in range(SLOTS)]; [t.start() for t in T]; threading.Thread(target=beats,daemon=True).start(); T[0].join()
