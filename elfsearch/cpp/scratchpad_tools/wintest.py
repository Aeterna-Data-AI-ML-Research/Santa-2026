"""wintest.py : does the job server (with the descent and weak-run patches of 31 Dec) still send every shorter set to the fit-and-merge step?
Runs result() of a COPY of the live farm_master.py with its file roots pointed at fm_test/ and the fit / merge calls replaced by a recorder,
so nothing of the live bench, the records or the queue is touched."""
import sys, os, shutil, time, importlib, types
S = '/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; T = S + 'fm_test/'
shutil.copy('/Volumes/pics/kaggle/santa/elfsearch/cpp/farm/farm_master.py', T + 'fm3.py'); shutil.copy('/Volumes/pics/kaggle/santa/elfsearch/cpp/farm/worker.py', T + 'worker.py')
os.environ['RESEARCH'] = '1'; sys.path.insert(0, '/Volumes/pics/kaggle/santa/elfsearch/cpp'); sys.path.insert(0, T); sys.argv = ['fm3.py']
m = importlib.import_module('fm3'); m.F = T; m.LIVE = T; m.save = lambda: None
for f in ('queue.txt', 'farm.log', 'ends0.jsonl', 'desc.jsonl'):
    if os.path.exists(T + f): os.remove(T + f)
shutil.rmtree(T + 'feeds', ignore_errors=True); os.makedirs(T + 'feeds'); shutil.copy(S + 'live/best.csv', T + 'best.csv')
calls = []
def fake_run(a, **kw):
    calls.append(' '.join(os.path.basename(str(x)) for x in a[:3])); return types.SimpleNamespace(stdout='', stderr='', returncode=0)
m.subprocess = types.SimpleNamespace(run=fake_run, Popen=None)
k = 'scored_0054'; rec = len(m.rd(T + 'best.csv')[k]); ok = True
def check(name, cond):
    global ok; ok &= bool(cond); print('PASS' if cond else 'FAIL', name)
def go(tag, b, vlen, ev=55_000_000, hist=25000):
    calls.clear(); m.W.clear(); m.W['wk'] = {'slots': 6, 'jobs': 0, 'done': 0, 'wins': 0, 'evr': [hist] * 20}
    m.JOBS.clear(); m.JOBS[1] = {'id': k, 'name': 'wk', 't0': time.time() - 2500, 'best': b, 'secs': 2200, 'tag': tag}
    vs = ' '.join(str(10**9 + i) for i in range(vlen))
    r = {'id': k, 'best': b, 'job': 1, 'seed': 7, 'wall': 2400, 'tag': tag, 's': 'S %s %d %s' % (k, vlen, vs), 'v': ['V %s %d %s' % (k, vlen, vs)] if vlen < b else [],
         'x': ['E %s start %d end %d best %d | shr 100 min %d ev %d skip 1' % (k, b, vlen, b, vlen, ev)]}
    m.result(r, 'wk'); return any('fit.py' in c for c in calls), any('merge_wins.py' in c for c in calls)
std = 'a40=99 a60=99 arm=a1 bench=eq1 eng=el1 hi=0.68 lo=0.25 rec=1 up=.0375'
check('normal run, set one shorter than the record: fit and merge are called', go(std, rec, rec - 1) == (True, True))
check('normal run, nothing shorter: no fit', go(std, rec, rec) == (False, False))
check('run from a throttled worker that still found a shorter set: fit and merge are called', go(std, rec, rec - 1, ev=5_000_000) == (True, True))
dz = 'a40=99 a60=99 arm=d2 b=%d bench=dz desc=3 eng=el1 feed=dz_0054_%d hi=0.68 lo=0.25 raw=1 up=.0375' % (rec + 2, rec + 2)
check('descent run, shorter than its start but not below the record: no fit, next level queued', go(dz, rec + 2, rec + 1) == (False, False) and os.path.exists(T + 'feeds/dz_0054_%d.txt' % (rec + 1)))
check('descent run that went below the record: fit and merge are called', go(dz, rec + 2, rec - 1) == (True, True))
fu = 'a40=99 a60=99 arm=hot bench=f1 eng=el1 hi=0.68 lo=0.25 rec=1 up=.0375'
check('follow-up run with a shorter set: fit and merge are called', go(fu, rec, rec - 2) == (True, True))
print('ALL PASS' if ok else 'SOME FAILED')
