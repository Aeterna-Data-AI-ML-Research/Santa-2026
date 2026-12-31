"""seed_evr.py : write each worker's usual speed (events per CPU second of its last 200 standard bench runs before 10:30 on 31 Dec) into farm/state.json,
so the job server's weak-run guard has a healthy reference from its first run. Run only while the job server is stopped."""
import re, json, os, collections
S = '/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
L = []; p = ''; day = 0
for l in open(S + 'farm/farm.log', errors='replace'):
    m = re.match(r'(\d\d:\d\d) ', l)
    if not m: continue
    t = m.group(1)
    if p > '20:00' and t < '04:00': day += 1
    p = t
    if ' x ' in l[:9] and ' ev ' in l and 'bench=' in l and 'hi=0.68' in l and 'walk' not in l and 'eng=el1' in l: L.append((day, t, l))
D = max(d for d, _, _ in L); R = collections.defaultdict(list)
for d, t, l in L:
    if d < D - 1 or (d == D and t >= '10:30'): continue
    R[l.rstrip().split('@')[-1]].append(round(int(re.search(r' ev (\d+)', l).group(1)) / 2200))
f = S + 'farm/state.json'; st = json.load(open(f))
for w, v in R.items():
    if w in st['W']: st['W'][w]['evr'] = v[-200:]; st['W'][w].pop('weakt', None); print(w, 'runs', len(v[-200:]), 'p75', sorted(v[-200:])[int(len(v[-200:]) * .75)])
open(f + '.tmp', 'w').write(json.dumps(st)); os.replace(f + '.tmp', f)
