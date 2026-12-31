"""desctest.py : unit test of desc_step from the patched test copy of the job server (fm_test/fm.py), with a real puzzle and stub files."""
import ast, sys, os, re, json, threading, shutil
sys.path.insert(0, '/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd, P, replay
S = '/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; T = S + 'fm_test/'
src = open(T + 'fm.py').read(); tree = ast.parse(src)
fn = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'desc_step'][0]
logs = []
G = {'P': P, 'rd': rd, 'LIVE': T, 'F': T, 're': re, 'json': json, 'os': os, 'L': threading.Lock(), 'log': lambda *a: logs.append(' '.join(map(str, a)))}
exec(compile(ast.Module([fn], []), 'fm', 'exec'), G); step = G['desc_step']
shutil.copy(S + 'live/best.csv', T + 'best.csv'); k = 'scored_0054'; B = rd(T + 'best.csv'); rec = len(B[k]); p = P[k]
vals = [x for x in dict.fromkeys(replay(p, B[k])) if x not in p.start_set] + [10**12 + i for i in range(9)]
def S_line(n): return ('S %s %d ' % (k, n) + ' '.join(map(str, vals[:n]))).split()
def V_line(n): return 'V %s %d ' % (k, n) + ' '.join(map(str, vals[:n]))
def q(): return [l for l in open(T + 'queue.txt').read().split('\n') if l] if os.path.exists(T + 'queue.txt') else []
def reset():
    for f in ('queue.txt', 'desc.jsonl'):
        if os.path.exists(T + f): os.remove(T + f)
    logs.clear()
tag = lambda b, n: 'a40=99 a60=99 arm=d%d b=%d bench=dz desc=%d eng=el1 feed=dz_0054_%d hi=0.68 lo=0.25 raw=1 up=.0375' % (b - rec, b, n, b)
ok = True
def check(name, cond):
    global ok; ok &= bool(cond); print('PASS' if cond else 'FAIL', name)
# 1 no gain, tries left -> the same line again with desc one lower
reset(); step(k, rec + 3, S_line(rec + 3), [], {'tag': tag(rec + 3, 3), 'seed': 1}, 3)
check('no gain, retry', q() == ['0054 2200 a40=99 a60=99 hi=0.68 lo=0.25 up=.0375 bench=dz arm=d3 desc=2 raw=1 feed=dz_0054_%d b=%d eng=el1' % (rec + 3, rec + 3)])
# 2 no gain, last try -> gave up
reset(); step(k, rec + 3, S_line(rec + 4), [], {'tag': tag(rec + 3, 1), 'seed': 1}, 1)
check('gave up', q() == [] and 'gave up at +3' in logs[-1])
# 3 gain by one -> feed written, two runs one level down
reset(); step(k, rec + 3, S_line(rec + 2), [], {'tag': tag(rec + 3, 2), 'seed': 1}, 2)
f2 = T + 'feeds/dz_0054_%d.txt' % (rec + 2); t = open(f2).read().split() if os.path.exists(f2) else []
ns = int(t[2]); nt = int(t[3 + ns]); nv = int(t[4 + ns + nt])
check('gain: feed and two runs', len(q()) == 2 and all('arm=d2 desc=3 raw=1 feed=dz_0054_%d b=%d' % (rec + 2, rec + 2) in l for l in q()) and nv == rec + 2 and len(t) == 5 + ns + nt + nv and len(open(T + 'desc.jsonl').read().split('\n')) == 2)
# 4 the same level again -> branch ends
n0 = len(q()); step(k, rec + 3, S_line(rec + 2), [], {'tag': tag(rec + 3, 2), 'seed': 2}, 2)
check('level already reached', len(q()) == n0 and 'already reached' in logs[-1])
# 5 reaches record length -> three normal runs
reset(); step(k, rec + 1, S_line(rec), [], {'tag': tag(rec + 1, 3), 'seed': 1}, 3)
check('record length: three normal runs', len(q()) == 3 and all('arm=eq feed=dz_0054_%d b=%d eng=el1' % (rec, rec) in l and 'raw' not in l and 'desc' not in l for l in q()))
# 6 below the record through a V line -> nothing queued here
reset(); step(k, rec + 1, S_line(rec + 1), [V_line(rec - 1)], {'tag': tag(rec + 1, 3), 'seed': 1}, 3)
check('below the record', q() == [] and 'below the record' in logs[-1] and not os.path.exists(T + 'feeds/dz_0054_%d.txt' % (rec - 1)))
# 7 the record caught up with this start
reset(); step(k, rec, S_line(rec), [], {'tag': tag(rec, 3), 'seed': 1}, 3)
check('record caught up', q() == [] and 'ended' in logs[-1])
# 8 a V line two levels down beats the S line one level down
reset(); os.remove(T + 'feeds/dz_0054_%d.txt' % (rec + 2)); step(k, rec + 4, S_line(rec + 3), [V_line(rec + 2)], {'tag': tag(rec + 4, 3), 'seed': 1}, 3)
check('takes the shortest set', len(q()) == 2 and 'arm=d2' in q()[0] and os.path.exists(T + 'feeds/dz_0054_%d.txt' % (rec + 2)))
# 9 a stopped run with a shorter S line is not used
reset(); step(k, rec + 5, S_line(rec + 4), [], {'tag': tag(rec + 5, 3), 'seed': 1, 'stop': 'early'}, 3)
check('stopped run not used', len(q()) == 1 and 'desc=2' in q()[0])
print('ALL PASS' if ok else 'SOME FAILED'); print('\n'.join(logs[-3:]))
