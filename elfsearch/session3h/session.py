"""Adaptive host. The process stops search at the fixed 160-minute cutoff, reserving 20 minutes for validation."""
from common import *
import fcntl, traceback, concurrent.futures as cf
import numpy as np
B=Path('/private/tmp/elf-3h')
BANK=S/'bank'; BANK.mkdir(exist_ok=True)
joblog=S/'cpu.jsonl'
modes=['hybrid','value','neural','deep']
weights=[.4,.25,.2,.15]
timing=[(0,'screen',100,50),(1200,'credit',100,50),(3000,'evolution',50,65),(5400,'deep',15,90),(7800,'exploit',15,90),(9600,'validation',0,0)]
def phase(at):
    return [s for s in timing if s[0]<=at-START][-1]
def history():
    return list(rows(S/'screen.jsonl'))+list(rows(S/'gpu.jsonl'))+list(rows(joblog))
def counts(events):
    out=defaultdict(Counter)
    for e in events:
        d=out[e['engine']];d['runs']+=1;d['wall']+=round(e.get('wall',0),2)
        if e.get('error'):d['errors']+=1;continue
        d.update(e.get('stats',{}))
        if e.get('program') and improving(e):d['verified_hits']+=1
    return {m:dict(d) for m,d in out.items()}
def best_rows(events):
    best={}
    for d in events:
        k=d['id']
        if d.get('program') and improving(d) and d['steps']<len(best.get(k,base[k])):
            info=validate(k,d['program'])
            if improving(info):best[k]=d['program']
    return best
def checkpoint(events,final=False):
    now=time.time()
    best=best_rows(events);score,csvdata=replay_all(best)
    if not (S/'candidate.csv').exists() or (S/'candidate.csv').read_bytes()!=csvdata:atomic(S/'candidate.csv',csvdata)
    data={'as_of':stamp(now),'timestamp':now,'elapsed_min':round((now-START)/60,2),'end':stamp(END),
          'search_cutoff':stamp(CUTOFF),'stage':phase(now)[1],'final_search_check':final,
          'puzzles':len({e['id'] for e in events if 'error' not in e}),'score':score,'sha256':hashlib.sha256(csvdata).hexdigest(),
          'gains':{k:len(base[k])-len(v) for k,v in best.items()},'runs':len(events),'engines':counts(events)}
    atomic(S/'checkpoint.json',data)
    record(S/'checkpoints.jsonl',data)
    print(stamp(),'checkpoint',score,len(events),data['stage'],flush=True)
    return data
def fit():
    # Six-accepted-transition returns are resampled every ten minutes.
    # The holdout consists of complete puzzle IDs, including scored_0345.
    path=S/'credit.tsv'
    if not path.exists():return {'rows':0}
    chunks=path.read_text().splitlines()[-90000:]
    if len(chunks)<100:return {'rows':len(chunks)}
    arr=np.loadtxt(io.StringIO('\n'.join(chunks)),ndmin=2)
    assert arr.shape[1]==18 and np.isfinite(arr).all()
    mask=arr[:,0]%5==0
    if (~mask).sum()<75:return {'rows':len(arr)}
    x,y=arr[~mask,1:-1],arr[~mask,-1]
    reg=np.eye(x.shape[1])*2;reg[0,0]=.001
    beta=np.linalg.solve(x.T@x+reg,x.T@y)
    result={'rows':len(arr),'train':len(y),'holdout':int(mask.sum()),'mean':float(y.mean())}
    if mask.any():
        truth=arr[mask,-1]
        result.update(mae=float(abs(arr[mask,1:-1]@beta-truth).mean()),mean_mae=float(abs(y.mean()-truth).mean()))
    atomic(S/'value.txt',' '.join(map(str,beta))+'\n')
    return result
def route(events,now):
    elapsed=now-START
    phase_start,name,size,jobtime=phase(now)
    index=json.loads((S/'rank.json').read_text());cohort=index['ids']
    signal=defaultdict(Counter);activity=defaultdict(Counter)
    for e in events:
        if 'error' in e:continue
        s=e.get('stats',{});k=e['id'];m=e['engine']
        if m not in modes:continue
        for counter in (signal[k],activity[m]):
            counter['s']+=e['wall'];counter['n']+=1;counter['good']+=int(e.get('gain',0)>0)
            counter['saved']+=max(0,e.get('gain',0))
            counter['kept']+=s.get('kept',0);counter['recovered']+=s.get('recoveries',0)
            counter['failed']+=s.get('failed_schedule',0)
    def score(k):
        d=signal[k]
        return (.2*index['metrics'][k]['score']+2*math.log1p(d['kept']/(d['s']+40))
                 +math.log1p(6*d['recovered']/(d['s']+70))+3*d['good']+.55/math.sqrt(1+d['n']))
    rng=random.Random(409+int(elapsed//600))
    ordered=sorted(cohort,key=lambda k:-score(k))
    n=max(1,size-int(size*.16))
    ids=list(dict.fromkeys(['scored_0345']+ordered))[:n]
    ids+=rng.sample([k for k in cohort if k not in ids],size-len(ids))
    activity_score=[]
    for m in modes:
        d=activity[m]
        activity_score.append(.2+min(1.5,math.log1p((d['kept']+4*d['recovered'])/(d['s']+100)))+4*d['saved'])
    share=[.72*w+.28*z/sum(activity_score) for w,z in zip(weights,activity_score)]
    if elapsed<1200:share=weights[:]
    if name=='deep':share[3]+=.18
    if name=='credit':share[1]+=.18
    tuning=S/'tune.json'
    if tuning.exists():
        rule=json.loads(tuning.read_text())
        if float(rule.get('until',END))>now:
            share=rule.get('weights',share)
            jobtime=min(120,max(15,int(rule.get('seconds',jobtime))))
            for k in rule.get('include',[]):
                if k in cohort and k not in ids:ids[-1]=k
    trained=fit()
    item=dict(timestamp=now,at=stamp(now),stage=name,ids=ids,weights={m:round(w/sum(share),5) for m,w in zip(modes,share)},
              seconds=jobtime,model=trained,ranking={k:round(score(k),4) for k in ids})
    atomic(S/'routing.json',item);record(S/'decisions.jsonl',item)
    return item
def parse_bank(text):
    lines=iter(text.splitlines())
    for line in lines:
        count=int(line)
        if not 1<=count<=4096:raise ValueError('Bad bank count')
        prog=[]
        for _ in range(count):
            o,a,b,d=next(lines).split();prog.append([o,int(a),int(b),int(d)])
        yield prog
def sig(k,v):return frozenset(replay(refs[k],v))
def archive(k,initial,children):
    seen=set();choices=[]
    for prog in children+[r['program'] for r in initial]:
        info=validate(k,prog)
        if info['added']<2 or info['removed']<5 or info['gain']< -2:continue
        key=sig(k,prog)
        if key in seen:continue
        seen.add(key);choices.append((key,{**info,'program':prog}))
    take=[]
    while choices and len(take)<8:
        def metric(pair):
            v,d=pair
            dist=min([len(v-w) for w,_ in take] or [0])
            return 3*d['gain']+.035*min(60,d['added'])+.05*min(70,dist)
        pick=max(choices,key=metric);choices.remove(pick);take.append(pick)
    return [item for _,item in take]
def execute(job):
    k,mode,seed,duration=job
    start=time.time();d=dict(id=k,engine=mode,seed=seed,budget=duration,at=stamp(),stage=phase(start)[1],start=len(base[k]))
    path=B/f'job-{seed}';path.mkdir(exist_ok=True)
    try:
        bank=BANK/(k+'.json')
        prior=json.loads(bank.read_text()) if bank.exists() else []
        source=encode(puzzles[k],base[k])+str(len(prior))+'\n'
        for r in prior:
            prog=r['program'];ElfVM.verify(puzzles[k],prog)
            source+=str(len(prog))+'\n'+''.join(' '.join(map(str,s))+'\n' for s in prog)
        args=[str(B/'engine'),mode,str(duration),str(seed),str(path),str(S/'value.txt')]
        r=subprocess.run(args,cwd=SIX,input=source,capture_output=True,text=True,timeout=duration+7)
        if r.returncode or not r.stdout.startswith('R '):raise RuntimeError((r.returncode,r.stderr[-400:]))
        prog=decode(puzzles[k],base[k],r.stdout)
        d.update(validate(k,prog))
        d['stats']={key:int(v) for key,v in re.findall(r'(\w+)=(\d+)',r.stderr)}
        if improving(d):d['program']=prog
        candidates=list(parse_bank((path/'bank').read_text()))
        stored=archive(k,prior,candidates+[prog])
        if stored:atomic(bank,stored)
        d['archive']=len(stored)
        credits=(path/'credit.tsv').read_text().splitlines()
        if credits:
            # Uniformly subsample large batches so one puzzle cannot crowd out experience.
            sample=random.Random(seed).sample(credits,min(128,len(credits)))
            with credit_lock,open(S/'credit.tsv','a') as f:
                for x in sample:print(int(k[-4:]),x,sep='\t',file=f)
        for file in ('bank','credit.tsv','best'):
            f=path/file
            if f.is_file():f.unlink()
        path.rmdir()
    except Exception as exc:
        d['error']=repr(exc)[:430]
        # A witness flushed before a process failure still has to pass both checkers.
        if (path/'best').exists():
            try:
                prog=next(parse_bank((path/'best').read_text()));info=validate(k,prog)
                if improving(info):d.update(info,program=prog)
            except Exception:pass
    d['finish']=time.time();d['wall']=round(d['finish']-start,4)
    return d
import threading
credit_lock=threading.Lock()
def main():
    lock=open(S/'cpu.lock','a+')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:return
    lock.seek(0);lock.truncate();lock.write(str(os.getpid()));lock.flush()
    if not (S/'rank.json').exists():rank()
    events=history();r=route(events,time.time()) if time.time()<CUTOFF else None
    checkpoint(events);jobs={}
    seed=max([e['seed'] for e in events if e.get('seed',0)>910000] or [910000])
    rng=random.Random(seed+323);visits=Counter(e['id'] for e in rows(joblog));duration_by_mode=Counter()
    nextcheck=START+300*(1+int((time.time()-START)//300))
    nextfit=START+600*(1+int((time.time()-START)//600))
    phase_id=phase(time.time())[1]
    def shouldstop():return time.time()>=CUTOFF or (S/'STOP').exists()
    with cf.ThreadPoolExecutor(max_workers=7) as pool:
        while not shouldstop() or jobs:
            now=time.time()
            if now>=nextcheck:
                checkpoint(history());nextcheck+=300
            if not shouldstop() and (now>=nextfit or phase(now)[1]!=phase_id):
                with credit_lock:r=route(history(),now)
                phase_id=phase(now)[1];nextfit=START+600*(1+int((now-START)//600))
            # Two workers collect early trajectories during the paired first screen.
            # Once it completes use seven logical cores for the four main searches.
            slots=2 if now<START+1200 and sum(1 for _ in rows(S/'screen.jsonl'))<200 else 7
            while not shouldstop() and len(jobs)<slots and time.time()+12<CUTOFF:
                busy={j[0] for j in jobs.values()}
                eligible=[k for k in r['ids'] if k not in busy]
                if not eligible:break
                if seed%10==0 and 'scored_0345' in eligible:k='scored_0345'
                else:k=min(eligible,key=lambda i:visits[i]-r['ranking'][i]*.27+rng.random()*1.15)
                mode=min(modes,key=lambda m:duration_by_mode[m]/max(.001,r['weights'][m]))
                secs=int(min(r['seconds'],CUTOFF-time.time()-9))
                seed+=1;job=(k,mode,seed,secs);visits[k]+=1;duration_by_mode[mode]+=secs
                jobs[pool.submit(execute,job)]=job
            if not jobs:
                if time.time()+12>=CUTOFF:break
                time.sleep(1);continue
            for task in cf.wait(jobs,timeout=3,return_when=cf.FIRST_COMPLETED).done:
                job=jobs.pop(task);d=task.result();record(joblog,d)
                if 'error' in d:print(stamp(),job,d['error'],flush=True)
                if d.get('program'):checkpoint(history())
                if d['wall']<1 and d.get('error'):time.sleep(3)
            atomic(S/'running.json',dict(pid=os.getpid(),updated=stamp(),timestamp=time.time(),jobs=list(jobs.values())))
    checkpoint(history(),True)
    atomic(S/'running.json',dict(updated=stamp(),timestamp=time.time(),jobs=[],complete=True))
if __name__=='__main__':main()
