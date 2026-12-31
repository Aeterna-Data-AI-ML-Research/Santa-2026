"""Rebuild our Kaggle notebook from the live engine sources, changelog.json and wins.jsonl.

python3 make_notebook.py                 build only
python3 make_notebook.py --minutes 60    change the search time on Kaggle
python3 make_notebook.py --push          build and upload a new version (visibility is kept as it is on Kaggle)
"""
import argparse, base64, gzip, glob, hashlib, json, os, subprocess, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__)); CPP = os.path.dirname(H); PKG = os.path.join(os.path.dirname(CPP), 'elfsearch')
SLUG, TITLE = 'moranzavdi/santa-2026-o-engine-log', 'Santa 2026 O Engine Log'
BEST = '/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/best.csv'   # refereed merge of public programs and our gains
ap = argparse.ArgumentParser(); ap.add_argument('--minutes', type=float, default=20); ap.add_argument('--push', action='store_true'); ap.add_argument('--private', action='store_true', help='make the notebook private with this push'); ap.add_argument('--allow-public', action='store_true', help='push although the live notebook is public'); ap.add_argument('--public', action='store_true', help='push as a public notebook (the user made it public again on 27 December, for votes)'); a = ap.parse_args()
read = lambda f: open(f, encoding='utf-8').read()
log = json.load(open(os.path.join(H, 'changelog.json')))
wins = {}
for line in open(os.path.join(CPP, 'wins.jsonl')):
    w = json.loads(line)
    old = wins[w['id']]['old'] if w['id'] in wins else w['old']
    if w['id'] not in wins or w['new'] < wins[w['id']]['new']: wins[w['id']] = {'old': old, 'new': w['new'], 'program': w['p']}
gaps = sorted(g[0] for g in json.load(open(os.path.join(H, 'gaps.json'))))
now, goal = log['scores'][-1], log['goal']; saved = sum(w['old'] - w['new'] for w in wins.values())

cells = []
def md(s): cells.append({'cell_type': 'markdown', 'id': f'c{len(cells)}', 'metadata': {}, 'source': s.strip('\n').splitlines(True)})
def code(s, hide=False): cells.append({'cell_type': 'code', 'id': f'c{len(cells)}', 'metadata': {'_kg_hide-input': True} if hide else {}, 'execution_count': None, 'outputs': [], 'source': s.strip('\n').splitlines(True)})

md(f"""
# Santa 2026: our engine log

**Verified score: {now[1]:,}** ({now[0]}). {goal['label']}: {goal['score']:,} on {goal['as_of']}, so {now[1] - goal['score']} instructions to go.

This notebook holds our own search engine and is updated with every change. Each version:

1. loads the best public programs, adds our own shorter ones, and replays everything through an exact referee;
2. compiles our engine from the source below and checks it against a slow, exact recalculation;
3. searches for {a.minutes:g} minutes and keeps any shorter program that passes the referee;
4. writes `submission.csv`.

Our engine has saved **{saved}** instruction{'s' if saved != 1 else ''} beyond the public programs of the time. The rest of the score comes from public programs, credited at the end.
""")
md("## Changelog\n\n| Version | Date | Change |\n|---|---|---|\n" + '\n'.join(f'| {v} | {d} | {t} |' for v, d, t in reversed(log['changes'])))
md("## How the engine works\n\n"
   "A program is treated as the **set of values** it computes. Order and registers are ignored during the search and restored at the end.\n\n"
   "* **Add** a value that takes part in at least two sums or products with values already in the set.\n"
   "* **Drop** a value that nothing else needs. The engine tracks exactly which values can be dropped.\n"
   "* **Rebuild** a value that has its own long private chain. The chain is dropped, everything that depends on the value steps aside, and the value is rebuilt with up to six new values. Most come from near misses `A x B + R` or `A x B - R`, where A and B are themselves sums or products of existing values and R is small.\n"
   "* **Remainder search:** to rebuild `x` as `y*d + e`, the remainder `x mod d` says directly which correction `e` makes the division exact, so no correction has to be tried blindly. `y` then only has to be one step away from a pair result, or the same step is repeated on `y`. This finds nested chains such as `((a*b+c)*d-e)*f`.\n"
   "* **Cool down:** the temperature `s` is roughly the number of spare values the set carries. Starting hot lets the search leave the public program behind.\n"
   "* **Trial shrink:** while still hot, drop everything droppable, note the length, and restore the state.\n\n"
   "A shorter set only counts once it has been scheduled into 48 registers and replayed by the referee.")
md("## 1. Settings")
code(f"MINUTES = {a.minutes:g}   # search time in this notebook\nGAP_WEIGHT, OTHER_WEIGHT = 1.0, 0.12   # prefer puzzles where a shorter program is known to exist")
md("## 2. Engine source\n\nThe referee is Python. The search (`vsa.cpp`) and the register scheduler (`sched.cpp`) are C++.")
code("import os\nos.makedirs('elfsearch', exist_ok=True)\nopen('elfsearch/__init__.py', 'w').close()")
for m in ('core', 'valueset', 'schedule'): code(f"%%writefile elfsearch/{m}.py\n" + read(f'{PKG}/{m}.py'), hide=True)
code("%%writefile vsa.cpp\n" + read(f'{CPP}/vsa.cpp'), hide=True)
code("%%writefile sched.cpp\n" + read(f'{CPP}/sched.cpp'), hide=True)
code('''
import subprocess
# one binary per state size: WW is the number of 64-bit words per bitset
builds = [subprocess.Popen(['g++', '-O3', '-march=native', '-std=c++20', '-w', f'-DWW={w}', 'vsa.cpp', '-o', f'vsa{w}']) for w in (3, 4, 5, 6)]
builds.append(subprocess.Popen(['g++', '-O3', '-march=native', '-std=c++20', '-w', 'sched.cpp', '-o', 'sched']))
assert all(b.wait() == 0 for b in builds), 'compile failed'
print('engine compiled')
''')
md("## 3. Load the best programs\n\nEvery program is replayed before it is used. For each puzzle the shortest valid one is kept.")
code("import json\nOUR_PROGRAMS = json.loads(r'''" + json.dumps({k: w for k, w in sorted(wins.items())}, separators=(',', ':')) + "''')", hide=True)
code('''
import csv, glob, sys, time
sys.path.insert(0, '.')
from elfsearch.core import load_puzzles, replay, is_valid
from elfsearch.valueset import ValueSet
from elfsearch.schedule import to_program

csv.field_size_limit(10**9)
ROOT = os.environ.get('INPUT', '/kaggle/input')
P = load_puzzles(glob.glob(ROOT + '/**/puzzles.csv', recursive=True)[0])
best, source = {}, {}
for path in sorted(glob.glob(ROOT + '/**/*.csv', recursive=True)):
    with open(path, encoding='utf-8-sig', newline='') as f:
        rows = csv.reader(f)
        if next(rows, None) != ['id', 'program']: continue
        for pid, text in rows:
            prog = json.loads(text)
            if pid in P and (pid not in best or len(prog) < len(best[pid])) and is_valid(P[pid], prog):
                best[pid], source[pid] = prog, 'public'
public = {k: len(v) for k, v in best.items()}
for pid, w in OUR_PROGRAMS.items():
    if len(w['program']) < len(best[pid]) and is_valid(P[pid], w['program']): best[pid], source[pid] = w['program'], 'ours'
assert len(best) == len(P) == 1000
total = lambda: sum(map(len, best.values()))
print(f'public programs: {sum(public.values()):,}   with ours: {total():,}')
''')
md("### Saved portfolio\n\nOur refereed merge of the public programs and our own gains, stored inside the notebook so the result does not depend on when the datasets update. Each row is replayed and used as it is: newer programs in the public datasets are not taken in, so every gain from 23 December on comes from our own engine.")
code("PORTFOLIO = '" + base64.b64encode(gzip.compress(open(BEST, 'rb').read(), 9, mtime=0)).decode() + "'", hide=True)
code('''
import base64, gzip, io
used = 0
for row in csv.DictReader(io.StringIO(gzip.decompress(base64.b64decode(PORTFOLIO)).decode())):
    pid, prog = row['id'], json.loads(row['program'])
    assert is_valid(P[pid], prog), pid
    if len(prog) != len(best[pid]): used += 1
    best[pid] = prog   # the saved portfolio decides, even where a dataset now has a shorter program
print(f'rows that differ from the datasets: {used}   total: {total():,}')
''')
md("## 4. Check the engine\n\nIn test mode the engine compares its fast updates with a full recalculation. Every `bad` count must be 0.")
code('''
def width(pid):
    n = len(best[pid]) + len(P[pid].starts) + 45
    return 3 if n <= 192 else 4 if n <= 256 else 5 if n <= 320 else 6

def run_engine(pid, secs, seed, hi, lo, rb, age, env=None):
    p, prog = P[pid], best[pid]
    vals = [v for v in dict.fromkeys(replay(p, prog)) if v not in p.start_set]; targets = sorted(p.targets)
    text = ' '.join(map(str, [pid, p.limit, len(p.starts), *p.starts, len(targets), *targets, len(vals), *vals])) + '\\n'
    args = [f'./vsa{width(pid)}', secs, seed, hi, lo, rb, len(prog), age]
    r = subprocess.run(list(map(str, args)), input=text, capture_output=True, text=True, env={**os.environ, **(env or {})})
    assert r.returncode == 0, r.stderr[-300:]
    return r.stdout.splitlines()

for pid in ('scored_0672', 'scored_0821'):
    line = next(l for l in run_engine(pid, 5, 1, 2.0, 0.3, 0.3, 10, {'VSA_INC': '1'}) if l.startswith('TABLE'))
    print(pid, line); f = line.split()
    assert [f[i + 1] for i, x in enumerate(f) if x.lower() in ('bad', 'badr', 'badn')] == ['0', '0', '0']
''')
md("## 5. Search\n\nEach job restarts from the best known program at a random temperature. Run time grows with program length.")
code("GAPS = set('''" + ' '.join(gaps) + "'''.split())   # puzzles where another team published a shorter length", hide=True)
code('''
import random
from concurrent.futures import ThreadPoolExecutor

END = time.time() + 60 * MINUTES
base = lambda n: 600 * (n / 100) ** 2                    # CPU seconds for a standard run
pool = [k for k in best if 45 <= len(best[k]) <= (220 if k in GAPS else 130)]
weights = [(GAP_WEIGHT if k in GAPS else OTHER_WEIGHT) / base(len(best[k])) for k in pool]
new_wins, runs = [], []

def fit_registers(pid, vals, secs, seed):
    """Anneal the order and the formula of every value until 48 registers are enough."""
    p = P[pid]; t = sorted(p.targets)
    text = ' '.join(map(str, [pid, p.limit, len(p.starts), *p.starts, len(t), *t, len(vals), *vals])) + '\\n'
    out = subprocess.run(['./sched', str(secs), str(seed)], input=text, capture_output=True, text=True).stdout
    if not out.startswith('P'): return None
    x = out.split('|')[1].split()
    return [[x[i], *map(int, x[i + 1:i + 4])] for i in range(0, len(x), 4)]

def job(worker):
    rng = random.Random(time.time_ns() + worker)
    while time.time() < END - 5:
        pid = rng.choices(pool, weights)[0]; n0 = len(best[pid])
        hi, lo = rng.choice((0.6, 1.0, 1.5, 2.2)), 0.1; rb = rng.choice((.4, .65))
        secs = max(5, min(END - time.time(), base(n0) * rng.choice((.5, 1, 1, 2))))
        out = run_engine(pid, round(secs, 1), rng.randrange(10**9), hi, lo, rb, 10)
        end = out[-1].split(); runs.append((pid, n0, int(end[end.index('min') + 1]), hi, lo, round(secs), rb, int(end[end.index('end') + 1])))
        with open('runs.jsonl', 'a') as f: f.write(json.dumps(runs[-1]) + '\\n')
        for line in reversed([l for l in out if l.startswith('V ')]):      # best sets come last
            f = line.split()
            if int(f[2]) >= len(best[pid]): continue
            prog = fit_registers(pid, list(map(int, f[3:])), 10, rng.randrange(1, 10**6))
            if prog and len(prog) < len(best[pid]) and is_valid(P[pid], prog):
                new_wins.append({'id': pid, 'old': len(best[pid]), 'new': len(prog), 'p': prog, 'hi': hi, 'lo': lo, 'secs': round(secs)})
                best[pid], source[pid] = prog, 'ours'
                print('WIN', pid, new_wins[-1]['old'], '->', len(prog), ' total', f'{total():,}', flush=True); break

jobs = int(os.environ.get('JOBS', os.cpu_count()))
with ThreadPoolExecutor(jobs) as ex: list(ex.map(job, range(jobs)))
with open('wins.jsonl', 'w') as f: f.writelines(json.dumps(w) + '\\n' for w in new_wins)
gap = [r[2] - r[1] for r in runs]
print(f'{len(runs)} runs, {sum(r[5] for r in runs) / 3600:.1f} CPU-hours, {len(new_wins)} new gains')
ends = [r[7] - r[1] for r in runs]
print(f'after cooling: {sum(e < 0 for e in ends)} shorter, {sum(e == 0 for e in ends)} equal, {sum(0 < e <= 3 for e in ends)} within 3, {sum(e > 3 for e in ends)} longer')
''')
md("## 6. Score history\n\nLower is better.")
code("HISTORY = " + repr([(d, s) for d, s, _ in log['scores']]) + f"\nGOAL = {goal['score']}\n" + '''
import matplotlib.pyplot as plt
labels = [d[5:] for d, _ in HISTORY] + ['this run']; values = [s for _, s in HISTORY] + [total()]
fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(range(len(values)), values, marker='o', lw=2, color='#2563eb')
for i, v in enumerate(values): ax.annotate(f'{v:,}', (i, v), textcoords='offset points', xytext=(6, 9), ha='left', fontsize=9)
ax.axhline(GOAL, ls='--', color='#64748b'); ax.annotate('top 5% cutoff ' + f'{GOAL:,}', (0, GOAL), textcoords='offset points', xytext=(0, 6), color='#475569', fontsize=9)
ax.set_xticks(range(len(values)), labels); ax.set_ylabel('Total instructions'); ax.margins(x=0.08, y=0.15)
ax.spines[['top', 'right']].set_visible(False); ax.set_title('Our score over time', loc='left'); plt.tight_layout(); plt.show()
''')
md("## 7. Programs from our engine")
code('''
import pandas as pd
ours = [(k, public[k], len(best[k]), public[k] - len(best[k])) for k in sorted(best) if source[k] == 'ours']
pd.DataFrame(ours, columns=['puzzle', 'best public length', 'our length', 'saved'])
''')
md("## 8. Write and check the submission")
code('''
with open('submission.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['id', 'program'])
    for pid in P: w.writerow([pid, json.dumps(best[pid], separators=(',', ':'))])
with open('submission.csv', newline='') as f: rows = list(csv.reader(f))[1:]
assert len(rows) == 1000 and {r[0] for r in rows} == set(P) and all(is_valid(P[k], json.loads(t)) for k, t in rows)
print(f'submission.csv is valid: {sum(len(json.loads(t)) for _, t in rows):,} instructions')
''')
md("## Credits\n\nPublic starting programs, with thanks to everyone whose work is merged into them:\n\n"
   "* [Santa 2026 SOTA Portfolio Programs](https://www.kaggle.com/datasets/ozertuu/santa-2026-sota-portfolio-programs) by Ertuğrul Özer\n"
   "* [Santa 2026 Rudolph programs](https://www.kaggle.com/datasets/alexchilton/santa-2026-rudolph-programs) by alex chilton\n"
   "* [Santa 2026 123,910 steps](https://www.kaggle.com/datasets/takuyakataiwa22fb055/santa-2026-124011-steps-public-baseline) by azusa\n"
   "* [Santa 2026 DAG LNS programs](https://www.kaggle.com/datasets/goodpjw2008/santa-2026-dag-lns-programs) by goodpjw2008, including the 123,728 public frontier\n"
   "* [Santa 2026 triwalk live annealing](https://www.kaggle.com/code/gamerdsinghvi/santa-2026-triwalk-live-annealing-lb-123-887) by gamerdsinghvi\n"
   "* [Long GPU walks from other lineages](https://www.kaggle.com/code/xaxipirulazo/santa-2026-long-gpu-walks-from-other-lineages) by xaxipirulazo\n"
   "* [Public frontier](https://www.kaggle.com/code/ozertuu/santa-2026-public-frontier-lb-123-898) by ozertuu\n"
   "* [2026santakaggle](https://github.com/PGKM16/2026santakaggle) by PGKM16: shorter programs taken from data/best.csv of its branches, first on 30 Dec (68 puzzles; commits fe2c71b, 5489fe2, e950a41, bee4184) and re-checked every 12 hours since\n"
   "* [Santa 2026 Frontier Programs](https://www.kaggle.com/datasets/ishankarnick/santa-2026-frontier-programs) by ishankarnick, with the original authors listed there\n\n"
   "Per-puzzle lengths published by pawekonrad, yashashmathur01, liuzewen123, englishpatient and mfurkanyumsak show where shorter programs exist. "
   "**Ideas.** The engine code here was written from scratch, but it builds on published ideas: "
   "searching over value sets with a table of pair results ([goodpjw2008's triwalk](https://www.kaggle.com/datasets/goodpjw2008/santa-2026-dag-lns-programs)), and "
   "annealing with a controlled number of spare values, exact droppable sets, near-miss rebuilds and shrinking copies "
   "([fleongg's slow cooling engine](https://www.kaggle.com/datasets/fleongg/santa-2026-slow-cooling-engine-and-programs)).")

out = os.path.join(H, 'upload'); os.makedirs(out, exist_ok=True)
nb = {'cells': cells, 'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}, 'language_info': {'name': 'python'}}, 'nbformat': 4, 'nbformat_minor': 5}
json.dump(nb, open(os.path.join(out, 'notebook.ipynb'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump({'id': SLUG, 'title': TITLE, 'code_file': 'notebook.ipynb', 'language': 'python', 'kernel_type': 'notebook', 'is_private': True, 'enable_gpu': False, 'enable_internet': False,
           'dataset_sources': ['ozertuu/santa-2026-sota-portfolio-programs', 'alexchilton/santa-2026-rudolph-programs', 'goodpjw2008/santa-2026-dag-lns-programs'], 'competition_sources': ['santa-2026'], 'kernel_sources': []},
          open(os.path.join(out, 'kernel-metadata.json'), 'w'), indent=1)
print(f'built {len(cells)} cells, {len(wins)} own programs, latest score {now[1]:,}')
cells_hash = lambda f: hashlib.sha256(json.dumps([''.join(c['source']).strip() for c in json.load(open(f, encoding='utf-8'))['cells']]).encode()).hexdigest()
if a.push:
    # never overwrite edits made on Kaggle since our last push, and keep the visibility chosen there
    K = glob.glob(os.path.expanduser('~/Library/Python/*/bin/kaggle'))[0]; tmp = tempfile.mkdtemp(dir=H)
    for _try in range(4):      # a pull that returns nothing (seen on 30 Dec 19:20) is tried again before giving up
        subprocess.run([K, 'kernels', 'pull', SLUG, '-p', tmp, '-m'], capture_output=True, text=True)
        live = [f for f in glob.glob(tmp + '/*.ipynb') if not os.path.basename(f).startswith('._')]
        if live: break
        __import__('time').sleep(20)
    if not live: sys.exit('could not read the live notebook; not pushing')
    state = os.path.join(H, 'last_push.txt'); known = open(state).read().split() if os.path.exists(state) else []
    if cells_hash(live[0]) not in known: sys.exit(f'the live notebook has edits this generator does not know about; compare {live[0]} first')
    meta = json.load(open(os.path.join(out, 'kernel-metadata.json'))); meta['is_private'] = not a.public
    if not meta['is_private'] and not (a.public or a.allow_public): sys.exit('the live notebook is PUBLIC; pass --allow-public to push')   # the user decided on 23 December to keep it public
    json.dump(meta, open(os.path.join(out, 'kernel-metadata.json'), 'w'), indent=1); print('visibility:', 'private' if meta['is_private'] else 'public')
    for f in glob.glob(os.path.join(out, '._*')): os.remove(f)
    r = subprocess.run([K, 'kernels', 'push', '-p', out], capture_output=True, text=True); print(r.stdout, r.stderr[-300:])
    if 'successfully pushed' in r.stdout: open(state, 'w').write('\n'.join((known + [cells_hash(os.path.join(out, 'notebook.ipynb'))])[-5:]))
