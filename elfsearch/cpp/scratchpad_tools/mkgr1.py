"""mkgr1.py [--go] : bench batch gr1 (1 Jan): growth from nothing (engine gr1, arm grow) against one cooling from nothing with the unchanged engine (arm cool) in the same
2,200 s; 24 puzzles (12 same-size 39-bit, 12 mixed), proven-gap puzzles first. Measure: end length minus record, paired by puzzle. Fixed before the run: growth is
worth polishing runs if at least 3 of 24 ends are within +1 of the record; otherwise closed. The shorter mean alone is not a gain."""
import json,sys,os
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; G=json.load(open(S+'live/gap30.json')); R=json.load(open(S+'resid.json')); B=rd(S+'live/best.csv'); PR=json.load(open(S+'prio.json'))
def cls(k):
    b=[t.bit_length() for t in P[k].targets]; m=sum(b)/len(b)
    if R[k][1]: return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix'if 30<=m<50 else 'mixo'
def pick(c):
    x=[k for k in B if cls(k)==c and 120<=len(B[k])<=170]; return sorted(x,key=lambda k:(k not in G,-PR.get(k,0),k))[:12]
ids=pick('eq39')+pick('mix'); print(len(ids),[(k[-4:],len(B[k]),k in G) for k in ids])
new=[]
for k in ids: new+=['%s 2200 a40=99 a60=99 rec=1 bench=gr1 eng=gr1 arm=grow hi=5 lo=.25 up=.6'%k[-4:],'%s 2200 a40=99 a60=99 rec=1 bench=gr1 eng=el1 arm=cool hi=5 lo=.25 up=.6'%k[-4:]]
open(S+'gr1_ids.txt','w').write('\n'.join(k[-4:] for k in ids)+'\n'); print('lines',len(new),'CPU h %.0f'%(len(new)*2200/3600))
if '--go' in sys.argv:
    p=S+'farm/queue.txt'; q=[l for l in open(p).read().split('\n') if l.strip()]; assert not any('bench=gr1' in l for l in q)
    open(p+'.tmp','w').write('\n'.join(new+q)+'\n'); os.replace(p+'.tmp',p); print('queue',len(q),'->',len(new+q))
