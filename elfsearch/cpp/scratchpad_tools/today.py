#!/usr/bin/env python3
# today.py [HH:MM]  -- bench runs finished today since HH:MM, per batch and arm
import re, sys, collections
S = '/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad'
since = sys.argv[1] if len(sys.argv) > 1 else '00:00'
L = []; p = ''
for l in open(S + '/farm/farm.log', errors='replace'):
    m = re.match(r'(\d\d:\d\d) ', l)
    if not m: continue
    t = m.group(1)
    if p > '20:00' and t < '04:00': L = []
    p = t
    if ' run ' in l[:12] and t >= since and ' WEAK' not in l: L.append(l)
n = collections.Counter(); w = collections.Counter(); wn = collections.Counter(); wl = collections.defaultdict(list)
for l in L:
    a = re.search(r'arm=(\w+)', l); b = re.search(r'bench=(\w+)', l)
    k = (b.group(1) if b else '-') + ' ' + (a.group(1) if a else '-')
    x = re.search(r'wall (\d+)', l); e = re.search(r' end ([+-]\d+)', l)
    n[k] += 1; w[k] += int(x.group(1)) if x else 0
    if e and int(e.group(1)) < 0:
        wn[k] += 1; wl[k].append(l.split()[2][-4:] + e.group(1))
for k in sorted(n):
    print('%-14s %3d runs %5.1f cpu-h wins %d %s' % (k, n[k], w[k] / 3600, wn[k], ' '.join(wl[k])))
print('total', sum(n.values()), 'runs', round(sum(w.values()) / 3600, 1), 'cpu-h')
