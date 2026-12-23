"""Keep the current run alive with per-worker file locks. No scheduler is installed."""
from common import *
import fcntl
def held(name):
    with (S/name).open('a') as handle:
        try:fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB);return False
        except BlockingIOError:return True
def supervise():
    lock=(S/'watch.lock').open('a+')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:return
    workers={};attempt=Counter()
    while time.time()<CUTOFF-15 and not (S/'STOP').exists():
        for script,guard in [('screen','screen.lock'),('session','cpu.lock')]:
            if script=='screen' and (time.time()>=START+1185 or len(list(rows(S/'screen.jsonl')))>=200):continue
            if held(guard) or (script in workers and workers[script].poll() is None):continue
            if attempt[script]>=5:continue
            attempt[script]+=1
            with (S/(script+'.log')).open('a') as log:
                workers[script]=subprocess.Popen([sys.executable,'-Bu',str(S/(script+'.py'))],stdout=log,stderr=subprocess.STDOUT,cwd=ROOT)
        atomic(S/'watch.json',dict(at=stamp(),pid=os.getpid(),restarts=dict(attempt),cpu=held('cpu.lock'),screen=held('screen.lock'),gpu=held('gpu.lock')))
        time.sleep(15)
    print(stamp(),'Recovery monitor stopped')
if __name__=='__main__':supervise()
