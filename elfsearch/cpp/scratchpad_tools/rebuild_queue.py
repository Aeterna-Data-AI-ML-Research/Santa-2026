"""rebuild_queue.py : 2 Jan, after the loss of the old working folder: class table, win counts and the home farm queue rebuilt from the puzzles and the win records in the project"""
import sys,json,os,random,collections,time,subprocess
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import P,rd
S='/Volumes/pics/kaggle/santa/work/'; C='/Volumes/pics/kaggle/santa/elfsearch/cpp/'; B=rd(S+'live/best.csv')
R={k:[0,max(t.bit_length() for t in P[k].targets)-min(t.bit_length() for t in P[k].targets)<=4] for k in P}; json.dump(R,open(S+'resid.json','w'))
W=collections.defaultdict(set)
for f in ('wins.jsonl','fit_wins.jsonl'):
    for l in open(C+f):
        d=json.loads(l); W['%s_%d'%(d['id'],d['old'])].add(d['new'])
json.dump({k:[-1]*len(v) for k,v in W.items()},open(S+'softness_runs.json','w'))
print(subprocess.run([sys.executable,S+'prio.py'],capture_output=True,text=True).stdout)
PR=json.load(open(S+'prio.json')); G=json.load(open(S+'prio_groups.json')); random.seed(2); L=[]
mk=lambda k,b,a:'%s 880 a40=99 a60=99 rec=1 bench=%s arm=%s hi=0.68 lo=0.25 up=.0375 eng=el3 env=VSA_STRETCH:2.5'%(k[-4:],b,a)
for k in ('scored_0724','scored_0133'): L+=[mk(k,'f1','hot')]*10      # newest own records pay most
n={'eq39 won before':8,'eq39 never won':6,'mix40 won before':8,'mix first two runs':3,'mix tried 2+ times':2}
q=[]
for g,v in G.items():
    for k in v: q+=[mk(k,'s1',g.split()[0]+('w' if 'won before' in g else ''))]*n.get(g,0)
random.shuffle(q); L+=q; open(S+'farm/queue.txt','w').write('\n'.join(L)+'\n'); print('queue',len(L),'lines, CPU h',round(len(L)*880/3600))
json.dump({'win-DESKTOP-OQVHKT0':7,'mac-mzs-MacBook-Pro':11,'mac-local':5},open(S+'farm/slots.json','w'))
T=time.time(); json.dump({'W':{'mac-mzs-MacBook-Pro':{'slots':11,'jobs':2594,'done':2460,'wins':35,'last':T},'win-DESKTOP-OQVHKT0':{'slots':7,'jobs':2150,'done':2078,'wins':24,'last':T},'mac-local':{'slots':5,'jobs':353,'done':339,'wins':9,'last':T}},'JOBS':{},'rot':0,'rh':0,'sd':0,'ex':0},open(S+'farm/state.json','w'))
open(S+'farm/default.txt','w').write('\n'.join(k[-4:] for k in PR if PR[k]>.03)+'\n')
for n,v in (('cap','250'),('gap','7200'),('sub_count_d26','163'),('last_total','123127'),('last_pub_time',str(int(T)-4000))): open(S+'live/'+n,'w').write(v+'\n')
open(S+'rounddz','w').write('4\n'); open(S+'roundmode','w').write('short\n')
