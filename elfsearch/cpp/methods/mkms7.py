"""mkms7.py N : bench=ms7, long runs from scratch with and without the swap of shared numbers from remembered plans. hi=2.6 up=.34 (same as the cool part of a run from 5), 4,400 s; start = the record's values, forgotten at 2.6.
Real record runs (no raw): a shorter program is merged. Paired by puzzle; classes eq39 / mix30 / mix40, records of 120-175 steps. Batch ms6 leaves the queue (not decisive in a day)."""
import sys,os,json,random
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd
S='/Volumes/pics/kaggle/santa/work/'; B=rd(S+'live/best.csv'); PR=json.load(open(S+'prio.json')); random.seed(7)
ids=[k for k in PR if PR[k]>0 and 120<=len(B[k])<=175]; random.shuffle(ids); ids=ids[:int(sys.argv[1])]; new=[]
for k in ids:
    g=['%s 4400 a40=99 a60=99 bench=ms7 arm=%s rec=1 hi=2.6 lo=0.25 up=.34 eng=el4%s'%(k[-4:],a,e) for a,e in (('std',''),('swap',' env=VSA_PM:25+VSA_ME:12'))]; random.shuffle(g); new+=g
q=S+'farm/queue.txt'; L=[l for l in open(q).read().split('\n') if l.strip()]; n6=sum('bench=ms6 ' in l for l in L); L=[l for l in L if 'bench=ms6 ' not in l]; open(q+'.tmp','w').write('\n'.join(new+L)+'\n'); os.replace(q+'.tmp',q); print('ms6 lines taken out',n6,'| ms7 lines',len(new),'CPU h %.0f'%(len(new)*4400/3600))
