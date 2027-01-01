"""mkgap2.py [--go] : bench batch gap2 (1 Jan): standard reheats on records where a length table published since 31 Dec proves a shorter program, in the classes our engine
wins (eq39, mix30, mix40, 120+ steps) and that were not on the older gap map; 6 runs each. Question: do proven gaps win more than their class (5 %)?"""
import json,sys
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; G=json.load(open(S+'live/gap30.json')); R=json.load(open(S+'resid.json')); B=rd(S+'live/best.csv')
def cls(k):
    p=P[k]; b=[t.bit_length() for t in p.targets]; m=sum(b)/len(b)
    if R[k][1]: return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix%d'%(10*int(m//10))
ids=[k for k in sorted(G) if cls(k) in ('eq39','mix30','mix40') and 120<=len(B[k])<=200]
print(len(ids),'records',[(k[-4:],cls(k),len(B[k]),G[k][1]) for k in ids])
new=['%s 2200 a40=99 a60=99 rec=1 bench=gap2 eng=el1 arm=gap hi=0.68 lo=0.25 up=.0375'%k[-4:] for _ in range(6) for k in ids]; print('lines',len(new),'CPU h %.0f'%(len(new)*2200/3600))
if '--go' in sys.argv:
    import os
    p=S+'farm/queue.txt'; q=[l for l in open(p).read().split('\n') if l.strip()]; assert not any('bench=gap2' in l for l in q)
    open(p+'.tmp','w').write('\n'.join(new+q)+'\n'); os.replace(p+'.tmp',p); print('queue',len(q),'->',len(new+q))
