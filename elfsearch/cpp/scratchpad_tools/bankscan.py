"""bankscan.py : public program BANKS whose program is not in the second column (xaxipirulazo lineage bank, georgymamarin two-program lineages,
other_lineage_entries.csv ...). The start pickers mkeq / mkeq1 / mkdz read only 'id,program' tables, so these banks were never used as starts (found 31 Dec).
Counts, against the live record: valid programs SHORTER than the record (merge candidates), and other-lineage starts (under 60 % of the record's values)
at equal length and 1-4 steps longer, and how many of those puzzles have no start of that kind yet. Files are parsed as data only; every program is refereed.
Writes bank_pick.json = {id: {gap: [share, program, source]}} (least shared per puzzle and gap)."""
import sys, csv, json, glob, os, collections, time
sys.path.insert(0, '/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd, P, is_valid, feed
csv.field_size_limit(10**9)
S = '/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; R = json.load(open(S + 'resid.json')); DMAX = 4
def cls(k):
    p = P[k]; b = [t.bit_length() for t in p.targets]; m = sum(b) / len(b)
    if R[k][1]: return 'eq%d' % (10 * round((m + 1) / 10) - 1) if m > 30 else 'tiny'
    return 'mix%d' % (10 * int(m // 10))
def vals(k, prog):
    t = feed(P[k], prog).split(); ns = int(t[2]); nt = int(t[3 + ns]); nv = int(t[4 + ns + nt]); return set(t[5 + ns + nt:5 + ns + nt + nv])
B = rd(S + 'live/best.csv'); files = []
for f in glob.glob(S + 'poll/**/*.csv', recursive=True):
    if os.path.getsize(f) < 200000 or '/._' in f: continue
    try:
        r = csv.reader(open(f, encoding='utf-8-sig', errors='replace')); next(r); x = next(r)
        if x[0] in B and x[1][:1] != '[' and any(c[:2] == '[[' for c in x[2:]): files.append(f)
    except Exception: pass
print('bank files (program beyond the second column):', len(files), flush=True)
for f in files: print('  ', f.replace(S + 'poll/', '')[:110], os.path.getsize(f) // 1000, 'KB')
alt = collections.defaultdict(dict); nrow = 0
for f in files:
    try:
        for r in csv.reader(open(f, encoding='utf-8-sig', errors='replace')):
            if len(r) < 3 or r[0] not in B: continue
            t = next((c for c in r[2:] if c[:2] == '[['), None)
            if not t: continue
            nrow += 1; n = t.count('[') - 1
            if n <= len(B[r[0]]) + DMAX and t not in alt[r[0]]: alt[r[0]][t] = f
    except Exception as e: print('read error', f[-60:], e)
import gzip      # 31 Dec: JSON pools {id: [program, ...]} (ghazarosbarseghyan91 program pool: up to 24 programs per puzzle within +8, chosen for diversity)
for f in glob.glob(S + 'poll/**/pool*.json', recursive=True) + glob.glob(S + 'poll/**/pool*.json.gz', recursive=True):
    if '/._' in f: continue
    try:
        J = json.load(gzip.open(f, 'rt') if f.endswith('.gz') else open(f, errors='replace')); m = 0
        if not isinstance(J, dict): continue
        for k, L in J.items():
            if k not in B or not isinstance(L, list): continue
            for Q in L:
                if not (isinstance(Q, list) and Q and isinstance(Q[0], list) and len(Q[0]) == 4): continue
                nrow += 1; m += 1
                if len(Q) <= len(B[k]) + DMAX:
                    t = json.dumps(Q, separators=(',', ':'))
                    if t not in alt[k]: alt[k][t] = f
        print('  ', f.replace(S + 'poll/', '')[:110], 'programs', m)
    except Exception as e: print('read error', f[-60:], e)
print('program rows', nrow, '| distinct candidate texts within +%d of the record:' % DMAX, sum(len(v) for v in alt.values()), 'on', sum(1 for v in alt.values() if v), 'puzzles', flush=True)
have = collections.defaultdict(set)
for x in glob.glob(S + 'farm/feeds/*.txt'):
    n = os.path.basename(x)
    if n.startswith('rec_'): continue
    try:
        t = open(x).read().split(); ns = int(t[2]); nt = int(t[3 + ns]); nv = int(t[4 + ns + nt]); have[t[0]].add(frozenset(t[5 + ns + nt:5 + ns + nt + nv]))
    except Exception: pass
shorter = []; pick = collections.defaultdict(dict); nval = 0; t0 = time.time()
for k in sorted(alt):
    vr = vals(k, B[k]); seen = set()
    for txt, f in alt[k].items():
        try:
            Q = json.loads(txt)
            if not is_valid(P[k], Q): continue
            va = vals(k, Q)
        except Exception: continue
        nval += 1; d = len(Q) - len(B[k])
        if d < 0: shorter.append((k, d, f.replace(S + 'poll/', '')[:60])); continue
        key = frozenset(va)
        if key in seen: continue
        seen.add(key); sh = len(vr & va) / max(1, len(vr))
        if sh >= .6: continue
        new = key not in have[k]
        if d not in pick[k] or sh < pick[k][d][0]: pick[k][d] = [sh, Q, f.replace(S + 'poll/', '')[:60], new]
print('valid candidates', nval, '| %.0f s' % (time.time() - t0))
print('SHORTER than our record:', len(shorter), shorter[:12])
print('other-lineage starts (under 60 % shared), puzzles by gap and class; "new" = no feed with exactly this value set yet')
for d in range(DMAX + 1):
    ks = [k for k in pick if d in pick[k]]; big = [k for k in ks if len(B[k]) >= 120]; c = collections.Counter(cls(k) for k in big)
    print('  +%d: puzzles %d | 120+ steps %d | new among those %d | by class %s' % (d, len(ks), len(big), sum(1 for k in big if pick[k][d][3]), sorted(c.items())))
json.dump({k: {str(d): v for d, v in pick[k].items()} for k in pick}, open(S + 'bank_pick.json', 'w'))
e0 = [k for k in pick if 0 in pick[k] and len(B[k]) >= 120]
hf = {os.path.basename(x).split('_')[1][:4] for x in glob.glob(S + 'farm/feeds/eq*_*.txt')} | {os.path.basename(x).split('_')[1][:4] for x in glob.glob(S + 'farm/feeds/far_*.txt')}
print('equal length, 120+ steps: %d puzzles | of them without ANY equal-length far start so far: %d' % (len(e0), sum(1 for k in e0 if k[-4:] not in hf)))
