"""dzread.py : bench batch dz (descent of another lineage's longer program). Per gap level: runs, runs that ended shorter than their own start, the rate;
per puzzle the path so far; and the normal runs from record length (arm eq) with their wins."""
import re, json, os, collections
S = '/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
PK = json.load(open(S + 'dz_pick.json')) if os.path.exists(S + 'dz_pick.json') else {}
n = collections.Counter(); g = collections.Counter(); per = collections.defaultdict(list); eq = collections.defaultdict(list)
WK = {(x[0], x[1], x[2]) for x in json.load(open(S + 'dz_weak.json'))} if os.path.exists(S + 'dz_weak.json') else set(); nweak = 0      # runs at a fraction of the worker's speed, found before the server marked them
for l in open(S + 'farm/farm.log', errors='replace'):
    if ' run ' not in l[:12] or 'bench=dz' not in l: continue
    if ' WEAK' in l or (l[:5], l.split()[2], (re.search(r'\[(.*?)\]', l) or [0, ''])[1]) in WK: nweak += 1; continue
    k = l.split()[2][-4:]; a = re.search(r'arm=(\w+)', l).group(1); e = re.search(r' end ([+-]\d+)', l)
    if not e: continue
    e = int(e.group(1))
    if a == 'eq': eq[k].append(e); continue
    n[a] += 1; g[a] += e < 0; per[k].append('%s%s' % (a, '>' + a[0] + str(int(a[1:]) + e) if e < 0 else ''))
print('level   runs  shorter  rate')
for a in sorted(n): print('%-6s %5d %8d  %3.0f%%' % (a, n[a], g[a], 100 * g[a] / n[a]))
if n: print('all    %5d %8d  %3.0f%%   (reference: equal-length far starts win 24 %% of runs; the old test of longer starts caught 4 of 80)' % (sum(n.values()), sum(g.values()), 100 * sum(g.values()) / sum(n.values())))
D = collections.defaultdict(list)
if os.path.exists(S + 'farm/desc.jsonl'):
    for l in open(S + 'farm/desc.jsonl'):
        d = json.loads(l); D[d['id'][-4:]].append('%+d>%+d' % (d['from'] - d['rec'], d['to'] - d['rec']))
print('puzzles started', len(per), '| with at least one step down', len(D), '| reached record length', sum(1 for k in D if any(x.endswith('>+0') for x in D[k])), '| below the record', sum(1 for k in D if any('>-' in x for x in D[k])))
for k in sorted(D): print('  %s start +%s: %s%s' % (k, PK.get('scored_' + k, ['', '?'])[1], ' '.join(D[k]), (' | runs from record length: ' + ' '.join('%+d' % x for x in eq[k])) if eq[k] else ''))
ne = sum(len(v) for v in eq.values()); print('runs from record length (arm eq):', ne, '| wins', sum(x < 0 for v in eq.values() for x in v))
gu = [l for l in open(S + 'farm/farm.log', errors='replace') if ' desc ' in l[:12] and 'gave up' in l]; print('branches that gave up:', len(gu))
print('weak runs left out (a worker far below its usual speed):', nweak)
