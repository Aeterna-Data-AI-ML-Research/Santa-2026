"""pick14.py : candidates for the next round. Mixed-size puzzles, with the current gap to the bound.py limit, today's runs and their outcomes."""
import json,re,glob,subprocess,sys
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; D='/Volumes/pics/kaggle/santa/elfsearch/cpp/'
subprocess.run(['python3','bound.py'],cwd=D,capture_output=True)
b=json.load(open(S+'live/bound.json')); o=json.load(open(S+'bound_d26.json'))
txt=''
for f in glob.glob(S+'r1[0-9]logs/s*.txt')+glob.glob(S+'live/logs/s[1-4].txt')+[D+'slowmac.log',S+'slowmac_r9a.log']:
    try: txt+=open(f).read().replace('\\n','\n')+'\n'
    except Exception: pass
out={}
def note(k,x): out.setdefault(k,[]).append(x)
for m in re.finditer(r'run (scored_\d+) \d+ stopped at (\d+)%',txt): note(m[1],'s'+m[2])
for m in re.finditer(r'run (scored_\d+) \d+ end ([+-]\d+)',txt): note(m[1],'e'+m[2])
for m in re.finditer(r'run (scored_\d+) (\d+) slow.*?lengths \[(\d+)\]',txt): note(m[1],'e%+d'%(int(m[3])-int(m[2])))
live=''.join(open(f).read().replace('\\n','\n') for f in glob.glob(S+'live/logs/s[1-4].txt'))
run=set(re.findall(r'trace (scored_\d+)',live))
rows=[]
for k,v in b.items():
    if v[4]<=3 or v[1]<120: continue
    x=sorted(set(out.get(k,[]))); drop=o[k][1]-v[1]
    rows.append((v[0],k[-4:],v[1],round(v[3]),drop,' '.join(x),'RUN' if k in run else ''))
rows.sort(reverse=True)
lim=int(sys.argv[1]) if len(sys.argv)>1 else -1
print('gap id steps bits shortened-since-26-Dec outcomes')
for r in rows:
    if r[0]>=lim: print('%+3d %s %3d %2d %+d  %s %s'%(r[0],r[1],r[2],r[3],-r[4],r[5],r[6]))
