"""nb2txt.py : turn every pulled notebook under study3/ into text files under study3_txt/: NAME.md.txt (markdown cells only) and NAME.code.txt (code cells).
The notebooks are read as data (json), nothing is run. Prints sizes and the markdown headings of each."""
import json, os, glob, re
S = '/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; O = S + 'study3_txt/'; os.makedirs(O, exist_ok=True)
for f in sorted(glob.glob(S + 'study3/*/*.ipynb')):
    n = os.path.basename(os.path.dirname(f))
    try: nb = json.load(open(f, errors='replace'))
    except Exception as e: print(n, 'unreadable', e); continue
    md = []; code = []
    for c in nb.get('cells', []):
        s = c.get('source', ''); s = ''.join(s) if isinstance(s, list) else s
        (md if c.get('cell_type') == 'markdown' else code).append(s)
    m = '\n\n'.join(md); k = '\n\n# ---- cell ----\n'.join(code)
    m = re.sub(r'data:image/[^)"\s]{200,}', '[image]', m); k = re.sub(r"[A-Za-z0-9+/=]{400,}", '[long blob]', k)
    open(O + n + '.md.txt', 'w').write(m); open(O + n + '.code.txt', 'w').write(k)
    print('%-78s md %6d  code %7d' % (n[:78], len(m), len(k)))
