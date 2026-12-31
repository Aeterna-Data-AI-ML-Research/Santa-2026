import json,re,glob,statistics as st,sys
sys.path.insert(0,'.')
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
b=json.load(open(S+'live/bound.json')); g={x[0]:x[1]-x[2] for x in json.load(open(S+'live/gaps.json'))}
# slow-run outcomes: best end relative to the record at the start of the run
R={}
def add(k,d,full): R.setdefault(k,[]).append((d,full))
for f in glob.glob(S+'r8logs/s[1-4].txt')+glob.glob(S+'r9logs/s[1-4].txt')+glob.glob(S+'live/logs/s[1-4].txt'):
    t=open(f).read(); w={}
    for m in re.finditer(r'WIN (scored_\d+) (\d+) (\d+)',t): w[m[1]]=w.get(m[1],0)+1
    for m in re.finditer(r'run (scored_\d+) (\d+) slow.*?min (\d+)',t): add(m[1],min(int(m[3])-int(m[2]),-w.pop(m[1],0)),1)
    for m in re.finditer(r'run (scored_\d+) (\d+) stopped',t): add(m[1],9,0)
    for k,n in w.items(): add(k,-n,1)
for m in re.finditer(r'run (scored_\d+) (\d+) (end ([+-]\d+)|stopped)',open('slowmac.log').read()):
    if m[4] and abs(int(m[4]))>300: continue
    add(m[1],int(m[4]) if m[4] else 9,1 if m[4] else 0)
mix=[k for k,v in b.items() if v[4]>3]; rnd=[k for k,v in b.items() if v[4]<=3]
print('classes: mixed',len(mix),'random',len(rnd))
# least-squares fit of record length on targets and total bits inside the mixed class
import numpy as np
X=np.array([[1,b[k][5],b[k][5]*b[k][3],b[k][4]] for k in mix]); y=np.array([b[k][1] for k in mix]); c=np.linalg.lstsq(X,y,rcond=None)[0]; res=dict(zip(mix,y-X@c)); print('fit coef',c.round(3),'residual sd %.1f'%np.std(y-X@c))
def row(k): return '%s len %d bits %.0f sd %.1f tg %d gap %s resid %+.1f runs %s'%(k[-4:],b[k][1],b[k][3],b[k][4],b[k][5],g.get(k,'-'),res.get(k,0),R.get(k))
for name,cl in (('mixed',mix),('random',rnd)):
    t=[k for k in cl if k in R]; print(name,'tried',len(t))
    for lab,sel in (('gap',[k for k in t if k in g]),('no gap',[k for k in t if k not in g])):
        full=[k for k in sel if any(f for d,f in R[k])]; win=[k for k in sel if min(d for d,f in R[k])<0]
        print('  ',lab,'puzzles',len(sel),'with a full run',len(full),'winners',len(win),'steps',-sum(min(0,min(d for d,f in R[k])) for k in sel))
print('mixed tried:'); [print('  ',row(k)) for k in sorted(mix,key=lambda k:b[k][1]) if k in R]
