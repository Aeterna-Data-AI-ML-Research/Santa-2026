"""mkxo.py [--go] : bench batch xo = CROSSOVER start (31 Dec). Start = the UNION of our record's value set and an equal-length program of another lineage
(eq1_pick.json, share under 60 %), standard reheat 0.68 -> 0.25, 2200 s. Baselines: the other program alone as start wins 24 % of runs, the record alone 0-3 %.
Local probe (xo_probe.py, 0054, 15 s cold): a random-order prune of the union is +15..+20, after 15 s +3..+4; the parents stay at +0. One run per pair."""
import sys, os, json
sys.path.insert(0, '/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd, P, replay
S = '/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
B = rd(S + 'live/best.csv'); PK = json.load(open(S + 'eq1_pick.json')); GO = '--go' in sys.argv
def vs(p, prog): return [x for x in dict.fromkeys(replay(p, prog)) if x not in set(p.starts)]
lines = []
for k in sorted(PK):
    p = P[k]; b = len(B[k]); A = rd(S + PK[k][0][1])
    if len(A[k]) != b: print(k, 'skipped: the other program is not at record length any more'); continue
    rec = vs(p, B[k]); alt = vs(p, A[k]); rs = set(rec); u = rec + [x for x in alt if x not in rs]; s = list(p.starts); t = list(p.targets)
    if len(u) + len(s) + 60 > 440: print(k, 'skipped: union too large', len(u)); continue
    fn = 'xo_%s_%d' % (k[-4:], b)
    txt = f"{p.id} {p.limit} {len(s)} {' '.join(map(str, s))} {len(t)} {' '.join(map(str, t))} {len(u)} {' '.join(map(str, u))}\n"
    if GO: open(S + 'farm/feeds/' + fn + '.txt', 'w').write(txt)
    lines.append('%s 2200 a40=99 a60=99 hi=0.68 lo=0.25 up=.0375 bench=xo arm=u feed=%s b=%d eng=el1' % (k[-4:], fn, b))
    print(k[-4:], 'len', b, 'union', len(u), 'share %.0f%%' % (100 * len(rs & set(alt)) / len(rs)))
print(len(lines), 'lines')
if GO and lines:
    q = S + 'farm/queue.txt'; old = [l for l in open(q).read().split('\n') if l.strip()]
    open(q + '.tmp', 'w').write('\n'.join(lines + old) + '\n'); os.replace(q + '.tmp', q); print('queued in front of', len(old))
