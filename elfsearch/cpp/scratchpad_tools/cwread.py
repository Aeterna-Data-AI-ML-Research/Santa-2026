"""cwread.py : chained walks (bench cw) -- per puzzle: links reached, walks used, share of each link's value set with the record (and with the first link),
and the standard reheats from link 5 (arm far5) and link 10 (arm far10)."""
import sys, json, re, collections
sys.path.insert(0, '/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd, P, feed
S = '/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
B = rd(S + 'live/best.csv'); ids = json.load(open(S + 'cw_ids.json'))
def vals(k, prog):
    t = feed(P[k], prog).split(); ns = int(t[2]); nt = int(t[3 + ns]); nv = int(t[4 + ns + nt]); return set(t[5 + ns + nt:5 + ns + nt + nv])
C = collections.defaultdict(list)
for l in open(S + 'farm/chain.jsonl'):
    d = json.loads(l); C[d['id'][-4:]].append(d)
runs = collections.defaultdict(list); walks = collections.Counter()
for l in open(S + 'farm/farm.log', errors='replace'):
    if ' run ' not in l[:12] or 'bench=cw' not in l: continue
    k = l.split()[2][-4:]; a = re.search(r'arm=(\w+)', l).group(1); e = re.search(r' end ([+-]\d+)', l).group(1)
    if a == 'walk': walks[k] += 1
    else: runs[k, a].append(e)
tot = collections.Counter(); win = collections.Counter()
for k in sorted(x[-4:] for x in ids):
    key = [x for x in B if x.endswith(k)][0]; L = C.get(k, [])
    out = []
    if L:
        b = L[0]['b']; rec = vals(key, B[key]) if len(B[key]) == b else None; first = {str(x) for x in L[0]['vals']}
        for d in L:
            v = {str(x) for x in d['vals']}
            out.append('%d' % round(100 * len(v & rec) / len(rec)) if rec else '(%d)' % round(100 * len(v & first) / len(first)))
    r5 = runs.get((k, 'far5'), []); r10 = runs.get((k, 'far10'), [])
    for a, r in (('far5', r5), ('far10', r10)):
        tot[a] += len(r); win[a] += sum(1 for e in r if int(e) < 0)
    print('%s len %s links %2d walks %2d | share %% by link: %s | far5 %s | far10 %s' % (k, L[0]['b'] if L else '?', len(L), walks[k], ' '.join(out), ' '.join(r5) or '-', ' '.join(r10) or '-'))
for a in ('far5', 'far10'): print(a, win[a], 'wins in', tot[a], 'runs')
