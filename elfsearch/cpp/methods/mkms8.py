"""mkms8.py N : bench ms8 = start temperatures between the restart (.68) and from scratch (2.6): hi .9 (up .069) and 1.6 (up .185), growth = what a standard run has at that temperature, 4,400 s, on the first N puzzles of ms7 (whose std arm is the 2.6 point).
Keeps only those N puzzles of ms7 in the queue (Kaggle round 46 runs 16 others). Real record runs. Question: how much of the record is replaced, and how long are the ends, at each temperature?"""
import os,re,sys
S='/Volumes/pics/kaggle/santa/work/'; q=S+'farm/queue.txt'; L=[l for l in open(q).read().split('\n') if l.strip()]; M=[l for l in L if 'bench=ms7 ' in l]; R=[l for l in L if 'bench=ms7 ' not in l]; n=int(sys.argv[1])
import urllib.request,json
J=json.load(open(S+'farm/state.json')).get('JOBS',{}); run=[str(d.get('id',d.get('pid','')))[-4:] for d in J.values() if 'bench=ms7' in str(d)]
order=list(dict.fromkeys(run+[l.split()[0] for l in M]))[:n]; new=[]
for k in order: new+=[l for l in M if l.split()[0]==k]+['%s 4400 a40=99 a60=99 bench=ms8 arm=%s rec=1 hi=%s lo=0.25 up=%s eng=el4'%(k,a,h,u) for a,h,u in (('h09','0.9','.069'),('h16','1.6','.185'))]
open(q+'.tmp','w').write('\n'.join(new+R)+'\n'); os.replace(q+'.tmp',q); print('running ms7',run,'| puzzles kept',order,'| ms7 lines',len(M),'-> test lines',len(new),'CPU h %.0f'%(len(new)*4400/3600))
