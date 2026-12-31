"""mkdz.py [--go] [front=N] : bench batch dz = DESCENT of another lineage's LONGER program (31 Dec).
Known: an equal-length program of another lineage that shares under 60 % of the values with our record wins 24 % of standard runs. Programs 1-3 steps longer looked
dead (1 of 90, 0 of 84), but those runs were judged against OUR record length: the engine shrinks often only below its 'best', so a step from +3 to +2 was hardly
ever caught. Here every run is judged against the start's own length (queue options desc=3 raw=1 feed=dz_ID_LEN b=LEN; job server desc_step): a shorter end state
becomes the next start one level down, and at record length three normal runs start from it. Reading: farm/desc.jsonl and the 'desc' lines of farm.log (dzread.py).
Candidates: every table in poll/ of the last DAYS days, the PGKM16 branch tables, our pre-merge record; valid programs 1..DMAX steps longer than the live record
that share under 60 % with it; per puzzle the shortest, then the least shared. Classes eq39 / mix30 / mix40 / mix50, 120+ steps. Two lines per puzzle;
the first front=N puzzles (smallest gap first) go to the queue front, the rest behind batch own0."""
import sys, csv, json, glob, os, collections, time
sys.path.insert(0, '/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd, P, is_valid, feed
csv.field_size_limit(10**9)
S = '/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; R = json.load(open(S + 'resid.json')); DMAX = 4; DAYS = 4
X = dict(a.split('=') for a in sys.argv[1:] if '=' in a); FRONT = int(X.get('front', 20))
def cls(k):
    p = P[k]; b = [t.bit_length() for t in p.targets]; m = sum(b) / len(b)
    if R[k][1]: return 'eq%d' % (10 * round((m + 1) / 10) - 1) if m > 30 else 'tiny'
    return 'mix%d' % (10 * int(m // 10))
def vals(k, prog):
    t = feed(P[k], prog).split(); ns = int(t[2]); nt = int(t[3 + ns]); nv = int(t[4 + ns + nt]); return set(t[5 + ns + nt:5 + ns + nt + nv])
B = rd(S + 'live/best.csv')
ok = {k for k in B if cls(k) in ('eq39', 'mix30', 'mix40', 'mix50') and len(B[k]) >= 120}
files = sorted(glob.glob(S + 'gh_pgkm/files/*/best.csv')) + [S + 'gh_pgkm/best_before_merge.csv']
for f in glob.glob(S + 'poll/**/*.csv', recursive=True):
    if os.path.getsize(f) >= 200000 and os.path.getmtime(f) > time.time() - 86400 * DAYS: files.append(f)
print('tables', len(files), '| puzzles eligible', len(ok), flush=True)
alt = collections.defaultdict(dict)
for f in files:
    try:
        for r in csv.reader(open(f, encoding='utf-8-sig', errors='replace')):
            if len(r) >= 2 and r[0] in ok and r[1][:1] == '[':
                k = r[0]; n = r[1].count('[') - 1
                if not len(B[k]) + 1 <= n <= len(B[k]) + DMAX or r[1] in alt[k]: continue
                alt[k][r[1]] = f
    except Exception: pass
print('puzzles with a candidate text:', sum(1 for k in alt if alt[k]), '| distinct candidate programs:', sum(len(v) for v in alt.values()), flush=True)
best = {}
for k in sorted(alt):
    vr = vals(k, B[k]); seen = set()
    for txt, f in sorted(alt[k].items(), key=lambda x: x[0].count('[')):
        n = txt.count('[') - 1
        if k in best and n > len(B[k]) + best[k][1]: break      # a shorter far candidate is already chosen
        try:
            Q = json.loads(txt)
            if not is_valid(P[k], Q): continue
            va = vals(k, Q)
        except Exception: continue
        key = frozenset(va)
        if key in seen: continue
        seen.add(key); sh = len(vr & va) / max(1, len(vr))
        if sh >= .6: continue
        if k not in best or (len(Q) - len(B[k]), sh) < (best[k][1], best[k][0]): best[k] = (sh, len(Q) - len(B[k]), Q, f.replace(S, '')[:70])
h = collections.Counter(d for s, d, Q, f in best.values()); print('puzzles by gap of the chosen start:', sorted(h.items()), '| total', len(best))
hc = collections.Counter(cls(k) for k in best); print('by class:', sorted(hc.items()))
order = sorted(best.items(), key=lambda x: (x[1][1], x[1][0]))
_rk = collections.Counter(); _o = []
for it in order: _rk[it[1][1]] += 1; _o.append((_rk[it[1][1]], it[1][1], it))
order = [it for _, _, it in sorted(_o, key=lambda x: x[:2])]      # round robin over the gaps, so the first lines cover every level
for k, (s, d, Q, f) in order[:8]: print('  %s %s record %d start +%d share %.0f%% from %s' % (k[-4:], cls(k), len(B[k]), d, 100 * s, f))
if '--go' in sys.argv:
    L1 = []; L2 = []
    for i, (k, (s, d, Q, f)) in enumerate(order):
        nm = 'dz_%s_%d' % (k[-4:], len(Q)); open(S + 'farm/feeds/' + nm + '.txt', 'w').write(feed(P[k], Q).strip() + '\n')
        (L1 if i < FRONT else L2).extend(['%s 2200 a40=99 a60=99 hi=0.68 lo=0.25 up=.0375 bench=dz arm=d%d desc=3 raw=1 feed=%s b=%d eng=el1' % (k[-4:], d, nm, len(Q))] * 2)
    p = S + 'farm/queue.txt'; q = [l for l in open(p).read().split('\n') if l.strip()]
    i = max([j for j, l in enumerate(q) if 'bench=own0' in l or 'bench=eq1' in l] + [-1]) + 1
    out = L1 + q[:i] + L2 + q[i:]; assert len(out) == len(q) + len(L1) + len(L2)
    open(p + '.tmp', 'w').write('\n'.join(out) + '\n'); os.replace(p + '.tmp', p)
    json.dump({k: [s, d, len(Q), f] for k, (s, d, Q, f) in order}, open(S + 'dz_pick.json', 'w')); print('queued', len(L1), 'lines in front and', len(L2), 'behind line', i, 'of', len(q))
