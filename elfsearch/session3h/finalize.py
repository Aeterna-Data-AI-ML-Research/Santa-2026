"""Prepare and run the local notebook at the fixed cutoff. No network calls."""
from common import *
import fcntl
def main():
    lock=open(S/'finalize.lock','a+')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:return
    def stage(state):
        atomic(S/'finalize.json',dict(pid=os.getpid(),updated=stamp(),state=state))
    if (S/'local_test.json').exists() and (S/'package.json').exists():
        checked=json.loads((S/'local_test.json').read_text())
        if checked['at']>=stamp(CUTOFF) and checked['notebook']==hashlib.sha256((ROOT/'santa_dev20/kaggle/compact-basis-dev20.ipynb').read_bytes()).hexdigest():
            stage('verified');return
    while time.time()<END-140 and not (S/'STOP').exists():
        if time.time()>=CUTOFF:
            if json.loads((S/'running.json').read_text()).get('complete'):
                with (S/'gpu.lock').open('a+') as handle:
                    try:fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB);break
                    except BlockingIOError:pass
        stage('waiting');time.sleep(min(30,max(2,CUTOFF-time.time())))
    if (S/'STOP').exists() or time.time()>=END-140:
        stage('stopped');return
    for script in ['prepare.py','replay_notebook.py']:
        stage(script)
        subprocess.run([sys.executable,'-Bu',str(S/script)],cwd=ROOT,check=True,timeout=min(440,END-time.time()))
    stage('verified')
if __name__=='__main__':main()
