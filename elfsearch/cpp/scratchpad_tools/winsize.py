"""winsize.py : how much of the start does a winning run from a prepared start (feed=) change? For every bench win whose start was a feed file: values of the
start that the winning set dropped, values it added, and the bit length of the largest dropped value against the largest target."""
import re, os, sys
sys.path.insert(0, '/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import P
S = '/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
rows = []
for l in open(S + 'farm/farm.log', errors='replace'):
    if ' run ' not in l[:12] or 'feed=' not in l or 'raw=1' in l: continue
    e = re.search(r' end (-\d+)', l)
    if not e: continue
    k = l.split()[2]; fd = re.search(r'feed=([\w-]+)', l).group(1); sd = re.search(r'seed (\d+)', l).group(1); bn = re.search(r'bench=(\w+)', l); ar = re.search(r'arm=(\w+)', l)
    ff = S + 'farm/feeds/' + fd + '.txt'; wf = S + 'live/farm_%s_%s.txt' % (k, sd)
    if not (os.path.exists(ff) and os.path.exists(wf)): continue
    t = open(ff).read().split(); ns = int(t[2]); nt = int(t[3 + ns]); nv = int(t[4 + ns + nt]); st = set(map(int, t[5 + ns + nt:5 + ns + nt + nv]))
    V = [x.split() for x in open(wf).read().split('\n') if x[:2] == 'V ']
    if not V: continue
    w = min(V, key=lambda x: int(x[2])); p = P[k]; ws = {int(x) for x in w[3:]} - set(p.start_set); st -= set(p.start_set)
    dr = st - ws; ad = ws - st; tb = max(x.bit_length() for x in p.targets)
    rows.append((l[:5], k[-4:], (bn.group(1) if bn else '') + '/' + (ar.group(1) if ar else ''), len(st), len(ws), len(dr), len(ad), max((x.bit_length() for x in dr), default=0), tb))
print('time  puzzle batch/arm      start  win  dropped added  largest dropped value (bits) / largest target (bits)')
for r in rows: print('%s %s   %-14s %4d %4d %7d %5d   %d / %d' % r)
if rows:
    import statistics
    print('wins', len(rows), '| median dropped', statistics.median(r[5] for r in rows), '| median share of the start kept %.0f%%' % (100 * statistics.median(1 - r[5] / r[3] for r in rows)))
