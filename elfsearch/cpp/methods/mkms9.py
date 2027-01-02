"""mkms9.py N : 2 Jan 12:05: the home half of ms7 (from scratch) and the 1.6 start leave the queue; ms8 goes on with starts at .9 (up .069) and 1.1 (up .107), 4,400 s, on N records (the ten of ms7 first, then least-tried eq39 / mix30 / mix40 records of 120-200 steps)."""
import sys,os,json,random,re
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd
S='/Volumes/pics/kaggle/santa/work/'; q=S+'farm/queue.txt'; B=rd(S+'live/best.csv'); G=json.load(open(S+'prio_groups.json')); L=[l for l in open(q).read().split('\n') if l.strip()]
T=[l for l in L if 'bench=ms7 ' in l or 'bench=ms8 ' in l]; R=[l for l in L if l not in T]; old=list(dict.fromkeys(l.split()[0] for l in T)); began={l for l in re.findall(r'scored_(\d{4}) .*?bench=ms8 ',open(S+'farm/farm.log',errors='replace').read())}
run=set(); 
for v in json.load(open(S+'farm/state.json'))['JOBS'].values():
    if 'bench=ms8' in str(v): run.add((v['id'][-4:],re.search(r'arm=(\w+)',str(v))[1]))
random.seed(9); more=sorted(k[-4:] for g,v in G.items() if g in ('mix first two runs','mix40 won before','eq39 won before','eq39 never won') for k in v if 120<=len(B[k])<=200 and k[-4:] not in old+['0139','0023']); random.shuffle(more)
ids=(['0139','0023']+old+more)[:int(sys.argv[1])]; done={('0139','h09')}|run; new=[]
for k in ids:
    for a,h,u in (('h09','0.9','.069'),('h11','1.1','.107')):
        if (k,a) not in done: new.append('%s 4400 a40=99 a60=99 bench=ms8 arm=%s rec=1 hi=%s lo=0.25 up=%s eng=el4'%(k,a,h,u))
open(q+'.tmp','w').write('\n'.join(new+R)+'\n'); os.replace(q+'.tmp',q); print('test lines',len(T),'->',len(new),'on',len(ids),'records, CPU h %.0f'%(len(new)*4400/3600),'| already running',sorted(run))
