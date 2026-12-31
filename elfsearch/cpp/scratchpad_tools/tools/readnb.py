"""readnb.py : download the source of other teams' public notebooks (read only, never run) into read/ and list them"""
import glob, json, os, re, subprocess
from concurrent.futures import ThreadPoolExecutor
S = '/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
K = glob.glob(os.path.expanduser('~/Library/Python/*/bin/kaggle'))[0]
WHO = ('omralinovtllama', 'goodpjw2008', 'gamerdsinghvi', 'fleongg', 'leoprovorov', 'avazaku', 'ghazarosbarseghyan91')
out = subprocess.run([K, 'kernels', 'list', '--competition', 'santa-2026', '--sort-by', 'dateRun', '--page-size', '80'], capture_output=True, text=True, timeout=60).stdout
refs = [m[1] for m in (re.match(r'(\S+/\S+)\s', l) for l in out.split('\n')) if m and m[1].split('/')[0] in WHO]
def go(r):
    d = S + 'read/' + r.replace('/', '__'); os.makedirs(d, exist_ok=True)
    return r, subprocess.run([K, 'kernels', 'pull', r, '-p', d], capture_output=True, text=True, timeout=60).returncode
with ThreadPoolExecutor(4) as ex:
    for r in ex.map(go, refs): print(*r)
for f in sorted(glob.glob(S + 'read/*/*.ipynb')):
    nb = json.load(open(f)); md = [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'markdown']
    print(f[len(S) + 5:], len(nb['cells']), 'cells', sum(map(len, md)), 'characters of text')
