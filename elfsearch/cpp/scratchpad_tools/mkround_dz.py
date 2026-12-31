"""mkround_dz.py N [--dry] : DESCENT on one Kaggle notebook per round (31 Dec). Called at the end of mkround.py when scratchpad file rounddz exists
(its content = the notebook number, default 4). The other three notebooks keep the round's normal plan.
Why: shortening another lineage's longer program step by step works on the bench (a step down from +2..+4 in about 35 % of runs, from +1 in 2 of 18),
and the notebook body already does the chain by itself: a start with its own length as 'best' gets FOLLOW runs from every shorter state it reaches.
1. Harvest: programs of round N-1 that came from descent starts and are not records (the records were merged by merge_wins.py) become new levels
   farm/feeds/dz_ID_LEN.txt, with bench lines at the queue front like the job server's desc_step (2 descent runs, or 3 normal runs at record length).
2. Plan: for every puzzle its LOWEST level; record-length states first (4 runs each), then +1 states with the fewest runs so far, then +2, +3, +4;
   32 runs. Written as plan_rN_Q.json (order, starts = {id: [length, values]}), which nextr_c.sh builds into notebook Q (build_slow.py reads 'starts')."""
import sys, os, json, glob, re, collections, time
sys.path.insert(0, '/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd, P, is_valid, feed, replay
S = '/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; N = int(sys.argv[1]); DRY = '--dry' in sys.argv
Q = int((open(S + 'rounddz').read().split() or ['4'])[0]) if os.path.exists(S + 'rounddz') else 4
B = rd(S + 'live/best.csv'); FD = S + 'farm/feeds/'; OPT = 'a40=99 a60=99 hi=0.68 lo=0.25 up=.0375'; RUNS = 32
def vals_of(txt):
    t = txt.split(); ns = int(t[2]); nt = int(t[3 + ns]); nv = int(t[4 + ns + nt]); return [int(x) for x in t[5 + ns + nt:5 + ns + nt + nv]]
def levels(k): return sorted(int(os.path.basename(x)[:-4].split('_')[2]) for x in glob.glob(FD + 'dz_%s_*.txt' % k[-4:]))
def say(*a):
    m = time.strftime('%H:%M') + ' ' + ' '.join(str(x) for x in a); print(m, flush=True)
    if not DRY: open(S + 'night/chain.log', 'a').write(m + '\n')
# ---- 1. harvest round N-1
pp = S + 'plan_r%d_%d.json' % (N - 1, Q); wf = S + 'r%dlogs/wins_all.jsonl' % (N - 1); front = []; nh = 0
if os.path.exists(pp) and os.path.exists(wf) and 'starts' in json.load(open(pp)):
    prev = json.load(open(pp))['starts']; low = {}
    for l in open(wf, errors='replace'):
        try: e = json.loads(l)
        except Exception: continue
        k = e.get('id'); p = e.get('p')
        if k in prev and isinstance(p, list) and (k not in low or len(p) < len(low[k])): low[k] = p
    for k, p in sorted(low.items()):
        rec = len(B[k]); L = len(p)
        if p == B[k] or L < rec or L > rec + 4 or not is_valid(P[k], p): continue      # it became the record, or is stale
        lv = levels(k)
        if lv and min(lv) <= L: continue
        nh += 1; nm = 'dz_%s_%d' % (k[-4:], L)
        if not DRY: open(FD + nm + '.txt', 'w').write(feed(P[k], p).strip() + '\n')
        if L > rec: front += ['%s 2200 %s bench=dz arm=d%d desc=3 raw=1 feed=%s b=%d eng=el1' % (k[-4:], OPT, L - rec, nm, L)] * 2
        else: front += ['%s 2200 %s bench=dz arm=eq feed=%s b=%d eng=el1' % (k[-4:], OPT, nm, L)] * 3
        say('descent, Kaggle round', N - 1, k[-4:], 'from', prev[k][0], 'to', L, '(record %d)' % rec)
    if front and not DRY:
        q = S + 'farm/queue.txt'; old = [l for l in open(q).read().split('\n') if l.strip()]
        open(q + '.tmp', 'w').write('\n'.join(front + old) + '\n'); os.replace(q + '.tmp', q)
    say('descent harvest of round', N - 1, ':', len(low), 'puzzles with a shorter program,', nh, 'new levels,', len(front), 'bench lines')
# ---- 2. plan for round N
runs = collections.Counter()
for l in open(S + 'farm/farm.log', errors='replace'):
    if ' run ' in l[:12] and 'bench=dz' in l and ' WEAK' not in l:
        m = re.search(r'feed=(dz_\d+_\d+)', l)
        if m: runs[m.group(1)] += 1
for f in glob.glob(S + 'plan_r*_%d.json' % Q):
    try:
        for k, (bl, v) in json.load(open(f)).get('starts', {}).items(): runs['dz_%s_%d' % (k[-4:], bl)] += json.load(open(f))['order'][0].count(k)
    except Exception: pass
cand = collections.defaultdict(list)
for k in sorted(B):
    lv = levels(k)
    if not lv: continue
    L = lv[0]; d = L - len(B[k])
    if not 0 <= d <= 4: continue
    v = [x for x in dict.fromkeys(vals_of(open(FD + 'dz_%s_%d.txt' % (k[-4:], L)).read())) if x not in P[k].start_set]
    rv = set(x for x in replay(P[k], B[k]) if x not in P[k].start_set)
    if len(rv & set(v)) > .9 * len(rv): continue      # this state is (nearly) the record itself
    cand[d].append((runs['dz_%s_%d' % (k[-4:], L)], k, min(L, len(v)), v))
order = []; starts = {}
for r, k, bl, v in sorted(cand[0])[:4]: order += [k] * 4; starts[k] = [bl, v]
_q = {d: sorted(cand[d], key=lambda x: (x[0], x[1])) for d in (1, 2, 3, 4)}      # round robin over the gaps, fewest runs first (31 Dec 14:00, bench: ORIGINAL public programs
while len(order) < RUNS and any(_q.values()):                                       # at +1 gave 0 of 9, at +2..+4 9 of 23, so the round must not be all +1)
    for d in (1, 2, 3, 4):
        if _q[d] and len(order) < RUNS: r, k, bl, v = _q[d].pop(0); order.append(k); starts[k] = [bl, v]
_pf = S + 'plan_r%d_%d.json' % (N, Q)
if len(order) < 8 and not DRY and os.path.exists(_pf) and 'starts' in json.load(open(_pf)): os.remove(_pf)      # no stale descent plan for this round
if len(order) < 8: say('descent plan for round', N, ': too few starts (%d), notebook %d keeps the normal plan' % (len(order), Q)); sys.exit(0)
base = json.load(open(S + 'plan_r%d.json' % N)); gaps = collections.Counter(starts[k][0] - len(B[k]) for k in dict.fromkeys(order))
plan = dict(base, reheat=1, runs=8, order=[order], starts=starts)
if not DRY: json.dump(plan, open(S + 'plan_r%d_%d.json' % (N, Q), 'w'))
# the records of the normal plan are dealt again over the three other notebooks, so none is dropped because notebook Q changed its job
try:
    U = [list(dict.fromkeys(l)) for l in base['order']]
    if len(U) == 4 and all(U):
        m = max(1, len(base['order'][0]) // len(U[0])); A = [U[i % 4][i // 4] for i in range(4 * max(len(u) for u in U)) if i // 4 < len(U[i % 4])]
        oth = [q for q in range(4) if q != Q - 1]; new = list(base['order'])
        for j, q in enumerate(oth): new[q] = A[j::3] * m
        if not DRY: json.dump(dict(base, order=new), open(S + 'plan_r%d.json' % N, 'w'))
        say('normal plan of round', N, ':', len(A), 'records x', m, 'dealt over notebooks', [q + 1 for q in oth], 'runs per notebook', [len(new[q]) for q in oth])
except Exception as e: say('re-deal of the normal plan failed:', e)
say('descent plan for round', N, 'notebook', Q, ':', len(order), 'runs on', len(starts), 'puzzles, by gap', sorted(gaps.items()), '| levels available by gap', sorted((d, len(v)) for d, v in cand.items()))
