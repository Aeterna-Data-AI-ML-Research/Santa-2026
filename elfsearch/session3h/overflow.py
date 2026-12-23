"""Replay the first capped Metal cases once with larger match buffers, holding start and seed fixed."""
from common import *
import fcntl
from shared_helper import MetalSearch, search_case, shared_helper_control
guard=open(S/'overflow.lock','a')
fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
log=S/'gpu.jsonl'
native=ROOT/'santa_dev20'
engine=MetalSearch(Path('/private/tmp/santa-3h-metal/search.dylib'),(native/'shared_helper_gpu.kernels').read_text())
assert shared_helper_control(engine)['savings']==4
cases=list(rows(log))
used={(e['id'],e.get('retry_of')) for e in cases if 'retry_of' in e}
for e in cases:
    key=e['id']
    if (S/'STOP').exists() or time.time()>=min(START+1800,CUTOFF-120):break
    if e['round']<0 or (key,e['round']) in used or e.get('origin')!='baseline':continue
    lost=e.get('stats',{}).get('matches_outside_cap',0)
    if not lost:continue
    settings=e['settings'].copy()
    settings['match_cap']=min(200000,settings['match_cap']+lost)
    t=time.time()
    out=dict(id=key,engine='metal',round=-1-e['round'],retry_of=e['round'],start=len(base[key]),
             origin='baseline',settings=settings,at=stamp())
    try:
        result=search_case(puzzles[key],base[key],engine,settings)
        program=result.get('program') or base[key]
        out.update(validate(key,program))
        out['stats']=result['stats']
        if improving(out):out['program']=program
    except Exception as exc:out['error']=repr(exc)[:260]
    out['finish']=time.time();out['wall']=round(time.time()-t,3)
    record(log,out)
    print(key,e['round'],lost,out.get('stats',{}).get('matches_outside_cap'),out.get('gain'),out.get('error'),flush=True)
