"""Local Metal shared-helper sweep. Commit one record after each row, never publish from here."""
from common import *
from shared_helper import MetalSearch,search_case,shared_helper_control,default_settings
import fcntl, ctypes
lock=open(S/'gpu.lock','w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);lock.write(str(os.getpid()));lock.flush()
tmp=Path('/private/tmp/santa-3h-metal')
tmp.mkdir(exist_ok=True)
lib=tmp/'search.dylib'
native=ROOT/'santa_dev20'
subprocess.run(['clang++','-std=c++17','-O3','-fobjc-arc','-dynamiclib','-framework','Foundation','-framework','Metal',str(native/'shared_helper_metal.mm'),'-o',str(lib)],check=True)
backend=MetalSearch(lib,(native/'shared_helper_gpu.kernels').read_text())
control=shared_helper_control(backend)
print('Metal control',control['savings'],flush=True)
ids=json.loads((S/'rank.json').read_text())['ids']
log=S/'gpu.jsonl'
finished={(r['round'],r['id']) for r in rows(log) if not r.get('error')}
for epoch in range(100):
    if time.time()>=CUTOFF-90 or (S/'STOP').exists():break
    if epoch:
        path=S/'routing.json'
        if path.exists():ids=json.loads(path.read_text())['ids']
        random.Random(751+epoch).shuffle(ids)
    for k in ids:
        if time.time()>=CUTOFF-90 or (S/'STOP').exists():break
        if (epoch,k) in finished:continue
        init=base[k];origin='baseline'
        bank=S/'bank'/f'{k}.json'
        if epoch and bank.exists() and epoch%3:
            b=json.loads(bank.read_text())
            if b:
                init=b[epoch%len(b)]['program']
                ElfVM.verify(puzzles[k],init);origin='archive'
        sett=default_settings()|dict(seed=770720+epoch,one_cap=[18000,38000,53000][epoch%3],cuts=6,rounds=4+epoch%4,match_cap=20000,plans=90,
                 minimum_reach=2,raw_slack=3,slack=1+epoch%2,reconcile=56,retain_private=epoch%2,alternate_context=1)
        t=time.time()
        d=dict(id=k,engine='metal',round=epoch,start=len(init),origin=origin,settings=sett,at=stamp())
        try:
            r=search_case(puzzles[k],init,backend,sett)
            prog=r.get('program') or init
            d.update(validate(k,prog));d['stats']=r['stats']
            if improving(d):d['program']=prog
        except Exception as exc:d['error']=repr(exc)[:260]
        d['finish']=time.time();d['wall']=round(time.time()-t,3)
        record(log,d)
        if d.get('error') or d.get('program'):print(stamp(),k,d.get('error'),d.get('gain'),flush=True)
print('Metal sweep closed',stamp(),flush=True)
