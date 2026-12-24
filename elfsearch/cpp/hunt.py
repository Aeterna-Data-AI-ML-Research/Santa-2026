"""Throttled hunter: runs my annealer on proven-gap puzzles, referees finds, keeps live/best.csv current.
Own workers only: pauses (SIGSTOP) / resumes them so the machine keeps ~1.5 idle cores; no launches when memory is low."""
import json,random,time,os,signal,subprocess,threading,sys,csv,re
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'
END=time.time()+60*float(sys.argv[1]); MAXW=int(sys.argv[2]); LOG=open(HERE+'/hunt.log','a',buffering=1)
def log(*a): LOG.write(time.strftime('%H:%M:%S ')+' '.join(map(str,a))+'\n')
def sched_fit(k,vals,secs=10):
    p=P[k]; s=starts_of(p); t=list(p.targets); inp=' '.join(map(str,[k,p.limit,len(s),*s,len(t),*t,len(vals),*vals]))+'\n'
    o=subprocess.run(['nice','-n','15',HERE+'/sched',str(secs),str(random.randrange(1,10**6))],input=inp,capture_output=True,text=True).stdout
    if o[:1]!='P': return None
    x=o.split('|')[1].split(); pr=[[x[i],*map(int,x[i+1:i+4])] for i in range(0,len(x),4)]
    return pr if is_valid(p,pr) else None
J_ROUGH=.93; lock=threading.Lock(); running={}; paused=set()
def limits():
    mine={q.pid for q in list(running.values())}
    tot=me=0.0
    for l in subprocess.run(['ps','-axo','pid=,pcpu='],capture_output=True,text=True).stdout.split('\n'):
        f=l.split()
        if len(f)==2: tot+=float(f[1]); me+=float(f[1]) if int(f[0]) in mine else 0
    m=subprocess.run(['memory_pressure','-Q'],capture_output=True,text=True).stdout; free=int(re.search(r'(\d+)%',m).group(1))
    return max(0,min(MAXW,int((os.cpu_count()*100-(tot-me)-150)/100))),free,tot-me
allow=1; free=50
def governor():
    global allow,free
    while time.time()<END or running:   # keep managing until every run has ended (before: stopped 10 min after END and left paused runs frozen)
        try: allow,free,oth=limits()
        except Exception as e: log('gov',e); time.sleep(8); continue
        with lock:
            act=[q for q in running.values() if q.poll() is None]
            for i,q in enumerate(act):
                if i<allow and q.pid in paused: os.kill(q.pid,signal.SIGCONT); paused.discard(q.pid)
                elif i>=allow and q.pid not in paused: os.kill(q.pid,signal.SIGSTOP); paused.add(q.pid)
        log(f'cpu others {oth:.0f}% allow {allow} running {len(act)} paused {len(paused)} memfree {free}%'); time.sleep(12)
    with lock:
        for p in list(paused):
            try: os.kill(p,signal.SIGCONT)
            except OSError: pass
        paused.clear()
def save(k,prog):
    with lock:
        cur=rd(S+'best.csv')
        if len(prog)>=len(cur[k]) or not is_valid(P[k],prog): return False
        old=len(cur[k]); cur[k]=prog; tmp=S+'best.tmp'
        with open(tmp,'w',newline='') as h:
            w=csv.writer(h); w.writerow(['id','program']); [w.writerow([i,json.dumps(cur[i],separators=(',',':'))]) for i in P]
        os.replace(tmp,S+'best.csv'); log('WIN',k,old,'->',len(prog),'TOTAL',sum(map(len,cur.values())))
        open(HERE+'/wins.jsonl','a').write(json.dumps({'id':k,'old':old,'new':len(prog),'p':prog})+'\n'); return True
def jobs(): # hot restarts, re-reads jobs.json: {"ids":{id:cpu_secs}, "hi":[..], "lo":[..], "rb":[..]}
    n=0
    while True:
        n+=1; J=json.load(open(HERE+'/jobs.json')); ids=J['ids']; k=random.choices(list(ids),[J.get('w',{}).get(i,1/ids[i]) for i in ids])[0]
        yield k,round(ids[k]*random.choice(J['tf'])),random.choice(J['hi']),random.choice(J['lo']),random.choice(J['rb']),n,random.choice(J['age']),random.choice(J['up'])
def worker(i,it):
    while time.time()<END:
        if i>=allow or free<18: time.sleep(3); continue
        with lock: k,secs,hi,lo,rb,n,age,up=next(it)
        best=rd(S+'best.csv')[k]; vs=[x for x in dict.fromkeys(replay(P[k],best)) if x not in P[k].start_set]; rg=json.load(open(S+'starts_all.json')).get(k); jc=1.; x=random.choices(rg,[z[2] for z in rg])[0] if rg and random.random()<json.load(open(HERE+'/jobs.json')).get('jr',J_ROUGH) else None; vs,jc=(x[3],x[1]) if x else (vs,jc); ms=50; q=launch_x(P[k],vs,[],secs,int(time.time())%10**6+n*1000,hi,lo,rb,len(best),age,0,'vsr',{'VSA_MS':str(ms),'VSA_NM':'600','VSA_STAGE':'1','VSA_UP':str(up[0]),'VSA_PW':str(up[1]),'VSA_CY':str(up[2])})
        with lock: running[i]=q
        bestn=len(best); fails=0
        for l in q.stdout:
            if l[0]=='V':
                a=l.split()
                if int(a[2])<bestn:
                    pr=sched_fit(k,list(map(int,a[3:])))
                    if not pr: open(HERE+'/unsched_local.jsonl','a').write(json.dumps({'id':k,'n':int(a[2]),'best':bestn,'vals':list(map(int,a[3:]))})+'\n')
                    if pr and save(k,pr): bestn=len(pr)
                    else: fails+=1
            elif l[0]=='E': (log('run',k,len(best),'start',len(vs),'min',l.split()[l.split().index('min')+1],'end',l.split()[l.split().index('end')+1],'hi',hi,'lo',lo,'rb',rb,'up',*up,'t',secs,'unsched',fails,'share',jc,'ms',ms))
            elif l[:2]=='S ':
                a=l.split()
                if int(a[2])<len(vs) and int(a[2])<=len(best)+4:
                    with lock: open(S+'ends_mac.jsonl','a').write(json.dumps({'id':k,'n':int(a[2]),'ms':ms,'vals':list(map(int,a[3:]))})+'\n')
            else: log('odd',k,l.strip()[:80])
        q.wait()
        with lock: running.pop(i,None); paused.discard(q.pid)
if __name__=='__main__':
    it=jobs(); threading.Thread(target=governor,daemon=True).start(); time.sleep(2)
    T=[threading.Thread(target=worker,args=(i,it)) for i in range(MAXW)]; [t.start() for t in T]; [t.join() for t in T]; log('DONE')
