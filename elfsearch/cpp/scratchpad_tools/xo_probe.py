"""xo_probe.py IDS SECS HI LO [SEEDS=2] [UP=.0375] [ARMS=urx] : union-and-prune probe (31 Dec). For every puzzle with an equal-length program of another lineage
(eq1_pick.json) run the engine from u = the UNION of both value sets, r = our record, x = the other program, and print the smallest shrunk set of each run
relative to the record length. IDS = comma list of 4-digit ids or 'all'."""
import sys, json, re, time
sys.path.insert(0, '/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd, P, replay, launch_x
S = '/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
B = rd(S + 'live/best.csv'); PK = json.load(open(S + 'eq1_pick.json'))
ids = sorted(PK) if sys.argv[1] == 'all' else ['scored_' + x for x in sys.argv[1].split(',')]
T = float(sys.argv[2]); HI = float(sys.argv[3]); LO = float(sys.argv[4]); NS = int(sys.argv[5]) if len(sys.argv) > 5 else 2
UP = sys.argv[6] if len(sys.argv) > 6 else '.0375'; ARMS = sys.argv[7] if len(sys.argv) > 7 else 'urx'
ENV = {'VSA_NM': '600', 'VSA_STAGE': '1', 'VSA_UP': UP, 'VSA_PW': '2', 'VSA_RL': '0', 'VSA_TR': '1'}
def vs(p, prog): return [x for x in dict.fromkeys(replay(p, prog)) if x not in set(p.starts)]
for k in ids:
    if k not in PK: print(k, 'no pick'); continue
    p = P[k]; b = len(B[k]); rec = vs(p, B[k]); alt_file = PK[k][0][1]; A = rd(S + alt_file)
    if len(A[k]) != b: print(k, 'the other program is no longer at record length', len(A[k]), b); continue
    alt = vs(p, A[k]); rs = set(rec); uni = rec + [x for x in alt if x not in rs]
    print('%s len %d share %.0f%% union %d (+%d)' % (k[-4:], b, 100 * len(rs & set(alt)) / len(rs), len(uni), len(uni) - len(rec)), flush=True)
    for arm, v in (('u', uni), ('r', rec), ('x', alt)):
        if arm not in ARMS: continue
        res = []
        for s in range(NS):
            q = launch_x(p, v, [], T, 7000 + s, HI, LO, .8, b, 10, 0, 'vslow', ENV); o = q.stdout.read().split('\n'); q.wait()
            e = [l for l in o if l[:2] == 'E ']; m = re.search(r'start (\d+) end (\d+) best (\d+) \| shr (\d+) min (\d+)', e[0]) if e else None
            tr = [l.split() for l in o if l[:3] == 'TR ']
            res.append('start %s end %+d best %+d min %+d [%s]' % (m.group(1), int(m.group(2)) - b, int(m.group(3)) - b, int(m.group(5)) - b, ' '.join(x[2] + ':' + x[8] for x in tr[:: max(1, len(tr) // 6)])) if m else 'no E line: ' + ' | '.join(o[-2:])[:200])
        print('   ', arm, ' || '.join(res), flush=True)
