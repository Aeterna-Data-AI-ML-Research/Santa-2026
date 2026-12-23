from common import *
import concurrent.futures as cf,fcntl
lock=open(S/'screen.lock','w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);lock.write(str(os.getpid()));lock.flush()
cohort=rank()
path=S/'screen.jsonl'
def job(spec):
    i,k,mode=spec
    secs=min(25,START+1200-time.time()-5)
    if secs<1 or (S/'STOP').exists():return
    start=time.time();seed=170100+i
    d=dict(id=k,engine=mode,seed=seed,at=stamp(),start=len(base[k]),budget=secs)
    try:
        args=['/private/tmp/s6/revision/hybrid/learn','--time',str(secs),'--mode',mode,'--seed',str(seed)]
        r=subprocess.run(args,input=encode(puzzles[k],base[k]),capture_output=True,text=True,timeout=secs+5,check=True,cwd=SIX)
        if not r.stdout.startswith('R '):raise ValueError('No output')
        prog=decode(puzzles[k],base[k],r.stdout)
        d.update(validate(k,prog));d['stats']={k:int(v) for k,v in re.findall(r'(\w+)=(\d+)\b',r.stderr)}
        if improving(d):d['program']=prog
    except Exception as e:d['error']=str(e)[:250]
    d['wall']=round(time.time()-start,3);d['finish']=time.time();return d
done={(r['id'],r['engine']) for r in rows(path) if not r.get('error')}
jobs=[(i,k,m) for i,k in enumerate(cohort) for m in (['hybrid','neural'] if i%2==0 else ['neural','hybrid']) if (k,m) not in done]
with cf.ThreadPoolExecutor(max_workers=6) as pool:
    tasks=[pool.submit(job,item) for item in jobs]
    for task in cf.as_completed(tasks):
        d=task.result()
        if d:
            record(path,d)
            if 'error' in d or d.get('gain'):print(d['id'],d.get('gain'),d.get('error'),flush=True)
print('Screen done',stamp(),flush=True)
