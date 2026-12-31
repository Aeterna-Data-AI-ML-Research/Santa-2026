"""weaktest.py : functional test of the weak-run guard on the patched test copy of the job server (fm_test/fm2.py). Nothing of the live bench is touched:
the copy's file roots are pointed at fm_test/ and save() is switched off before any call."""
import sys, os, shutil, time, json, importlib
S = '/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; T = S + 'fm_test/'
shutil.copy('/Volumes/pics/kaggle/santa/elfsearch/cpp/farm/worker.py', T + 'worker.py'); os.environ['RESEARCH'] = '1'
sys.path.insert(0, '/Volumes/pics/kaggle/santa/elfsearch/cpp'); sys.path.insert(0, T); sys.argv = ['fm2.py']
m = importlib.import_module('fm2')
m.F = T; m.LIVE = T; m.save = lambda: None; m.WALKF = T + 'walk.json'; m.ST2 = T + 'st2.jsonl'
for f in ('queue.txt', 'farm.log', 'ends0.jsonl'):
    if os.path.exists(T + f): os.remove(T + f)
shutil.copy(S + 'live/best.csv', T + 'best.csv'); os.makedirs(T + 'feeds', exist_ok=True)
k = 'scored_0054'; b = len(m.rd(T + 'best.csv')[k]); ok = True
def check(name, cond):
    global ok; ok &= bool(cond); print('PASS' if cond else 'FAIL', name)
def logtxt(): return open(T + 'farm.log').read() if os.path.exists(T + 'farm.log') else ''
def q(): return [l for l in open(T + 'queue.txt').read().split('\n') if l] if os.path.exists(T + 'queue.txt') else []
def setup(tag, tail=False, hist=20):
    m.W.clear(); m.W['wk'] = {'slots': 10, 'jobs': 0, 'done': 0, 'wins': 0, 'evr': [25000] * hist}
    m.JOBS.clear(); m.JOBS[1] = {'id': k, 'name': 'wk', 't0': time.time() - 2500, 'best': b, 'secs': 2200, 'tag': tag, 'tail': tail}
def res(ev, tag_s=b): return {'id': k, 'best': b, 'job': 1, 'seed': 5, 'wall': 2400, 's': 'S %s %d ' % (k, tag_s) + ' '.join(str(10**9 + i) for i in range(tag_s)), 'x': ['E %s start %d end %d best %d | shr 100 min %d ev %d skip 1' % (k, b, b, b, b, ev)]}
tag = 'a40=99 a60=99 arm=a1 b=%d bench=eq1 eng=el1 feed=eq1_0054_1 hi=0.68 lo=0.25 up=.0375' % b
open(T + 'queue.txt', 'w').write('0001 2200 rec=1 bench=n2 arm=ctl eng=el1\n')
# A normal run
setup(tag); m.result(res(55_000_000), 'wk')
check('normal run: not flagged, history grows, queue untouched', ' WEAK' not in logtxt() and len(m.W['wk']['evr']) == 21 and len(q()) == 1 and 'weakt' not in m.W['wk'])
# B weak run from the front: line back at the front with wk=1, worker flagged, no end state kept
n0 = os.path.getsize(T + 'ends0.jsonl') if os.path.exists(T + 'ends0.jsonl') else 0
setup(tag); m.result(res(5_500_000), 'wk')
check('weak run: logged, line back at the front, worker flagged', ' WEAK ' in logtxt() and q()[0] == '0054 2200 ' + tag + ' wk=1' and len(q()) == 2 and m.W['wk'].get('weakt', 0) > time.time() - 5 and len(m.W['wk']['evr']) == 20 and (os.path.getsize(T + 'ends0.jsonl') if os.path.exists(T + 'ends0.jsonl') else 0) == n0)
# C weak probe run (taken from the end): line back at the end, no counter
setup('a40=99 a60=99 arm=ctl bench=n2 eng=el1 rec=1', tail=True); m.result(res(5_500_000), 'wk')
check('weak probe: line back at the end', q()[-1] == '0054 2200 a40=99 a60=99 arm=ctl bench=n2 eng=el1 rec=1' and len(q()) == 3)
# D third weak run of the same line: dropped
setup(tag + ' wk=2'); m.result(res(5_500_000), 'wk')
check('third weak run: not put back', len(q()) == 3 and 'nowhere' in logtxt())
# E too little history: never flagged
setup(tag, hist=5); m.result(res(5_500_000), 'wk')
check('too little history: not flagged', 'weakt' not in m.W['wk'] and len(q()) == 3)
# F a 300 s walk is not judged
setup(tag); m.JOBS[1]['secs'] = 300; m.result(res(700_000), 'wk')
check('short walk: not judged', 'weakt' not in m.W['wk'])
# G tail pick: the last plain line, not a descent / chain / repeated line
open(T + 'queue.txt', 'w').write('0002 2200 rec=1 bench=a eng=el1\n0003 2200 rec=1 bench=b eng=el1\n0004 2200 desc=3 raw=1 feed=x b=9 bench=dz eng=el1\n0005 2200 rec=1 bench=c wk=1 eng=el1\n')
x = m.next_id(True, True)
check('tail pick takes the last plain line', x is not None and len(q()) == 3 and not any(l.startswith('0003') for l in q()))
x = m.next_id(True, False)
check('front pick unchanged', len(q()) == 2 and not any(l.startswith('0002') for l in q()))
# H a flagged worker with a job running gets no second job
m.W.clear(); m.W['wk'] = {'slots': 10, 'jobs': 0, 'done': 0, 'wins': 0, 'weakt': time.time()}; m.JOBS.clear(); m.JOBS[7] = {'id': k, 'name': 'wk', 't0': time.time(), 'tag': ''}
check('flagged worker: one probe at a time', m.job('wk', 10, m.VER) == {'wait': 300})
print('ALL PASS' if ok else 'SOME FAILED')
