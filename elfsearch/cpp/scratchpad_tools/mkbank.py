"""mkbank.py [--go] : starts from the public lineage BANKS (bank_pick.json, written by bankscan.py) for the test bench (31 Dec).
The pickers mkeq / mkeq1 / mkdz read only two-column tables, so the banks of xaxipirulazo and georgymamarin (program in a later column) were never used.
- equal length, under 60 % shared, 120+ steps, value set not used yet: 4 normal runs from it (bench=eq1 arm=bank), queue front.
- 1-4 steps longer: descent lines like mkdz (bench=dz arm=dN desc=3 raw=1). Only where no descent start of this puzzle exists at this level or below
  (the job server names levels dz_ID_LEN, so two lineages of one puzzle would end each other's branches). One line of every +1 start goes behind the
  front block of descent lines, everything else behind batch own0 / eq1.
Classes eq39 / mix30 / mix40 / mix50, 120+ steps. Every program was refereed by bankscan.py; the gap is taken against the live record again here."""
import sys, json, os, glob, collections
sys.path.insert(0, '/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd, P, is_valid, feed
S = '/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; R = json.load(open(S + 'resid.json'))
def cls(k):
    p = P[k]; b = [t.bit_length() for t in p.targets]; m = sum(b) / len(b)
    if R[k][1]: return 'eq%d' % (10 * round((m + 1) / 10) - 1) if m > 30 else 'tiny'
    return 'mix%d' % (10 * int(m // 10))
B = rd(S + 'live/best.csv'); PK = json.load(open(S + 'bank_pick.json')); DZ = json.load(open(S + 'dz_pick.json')) if os.path.exists(S + 'dz_pick.json') else {}
OPT = 'a40=99 a60=99 hi=0.68 lo=0.25 up=.0375'; eqL = []; d1 = []; rest = []; newpk = {}; skip = collections.Counter()
for k in sorted(PK):
    if len(B[k]) < 120 or cls(k) not in ('eq39', 'mix30', 'mix40', 'mix50'): continue
    for ds in sorted(PK[k], key=int):
        sh, Q, src, new = PK[k][ds]; d = len(Q) - len(B[k])
        if not new or not 0 <= d <= 4 or not is_valid(P[k], Q): continue
        if d == 0:
            nm = 'eqb_%s' % k[-4:]
            if '--go' in sys.argv: open(S + 'farm/feeds/' + nm + '.txt', 'w').write(feed(P[k], Q).strip() + '\n')
            eqL.extend(['%s 2200 %s bench=eq1 arm=bank feed=%s b=%d eng=el1' % (k[-4:], OPT, nm, len(Q))] * 4); continue
        lv = [int(os.path.basename(x)[:-4].split('_')[2]) for x in glob.glob(S + 'farm/feeds/dz_%s_*.txt' % k[-4:])]
        if lv and min(lv) <= len(Q): skip['a descent start of this puzzle exists at this level or below'] += 1; break
        nm = 'dz_%s_%d' % (k[-4:], len(Q))
        if '--go' in sys.argv: open(S + 'farm/feeds/' + nm + '.txt', 'w').write(feed(P[k], Q).strip() + '\n')
        ln = '%s 2200 %s bench=dz arm=d%d desc=3 raw=1 feed=%s b=%d eng=el1' % (k[-4:], OPT, d, nm, len(Q))
        if d == 1: d1.append(ln); rest.append(ln)
        else: rest.extend([ln] * 2)
        newpk[k] = [sh, d, len(Q), 'bank ' + src]; break
c = collections.Counter(v[1] for v in newpk.values())
print('equal-length runs', len(eqL), '| descent starts by gap', sorted(c.items()), '| total puzzles', len(newpk), '| of them not in the first descent pick', sum(1 for k in newpk if k not in DZ), '| skipped', dict(skip))
print('by class', sorted(collections.Counter(cls(k) for k in newpk).items()))
if '--go' in sys.argv:
    p = S + 'farm/queue.txt'; q = [l for l in open(p).read().split('\n') if l.strip()]
    j = 0
    while j < len(q) and 'bench=dz' in q[j]: j += 1
    i = max([n for n, l in enumerate(q) if 'bench=own0' in l or 'bench=eq1' in l] + [j - 1]) + 1
    out = eqL + q[:j] + d1 + q[j:i] + rest + q[i:]; assert len(out) == len(q) + len(eqL) + len(d1) + len(rest)
    open(p + '.tmp', 'w').write('\n'.join(out) + '\n'); os.replace(p + '.tmp', p)
    DZ.update(newpk); json.dump(DZ, open(S + 'dz_pick.json', 'w'))
    print('queued: %d equal-length runs in front, %d +1 lines after the front descent block (line %d), %d lines behind line %d | queue %d' % (len(eqL), len(d1), j, len(rest), i, len(out)))
