"""mkind.py [REPEATS] : 2 Jan 15:55, batch ind: INDEPENDENT runs repeated on the puzzles where they already end close to the record (hl/scr.py).
Two independent runs on one puzzle differ by about 2.1 steps (16 pairs of Kaggle round 46), so on close puzzles some must end below the record: estimate 5 to 7 % per run of 4,400 s.
Arms: h11 (from the record at 1.1, growth .107: most helper values are replaced) and std (from scratch at 2.6, growth .34), REPEATS each on 10 puzzles; puzzle order shuffled inside every repeat.
RULE SET BEFORE THE RUNS: 80 runs, about 4 wins expected; 2 or more = Kaggle rounds and home machines move to this method; 0 = closed. Reader: hl/indread.py"""
import sys,os,random
S='/Volumes/pics/kaggle/santa/work/'; q=S+'farm/queue.txt'; n=int(sys.argv[1]) if len(sys.argv)>1 else 4; random.seed(16)
ids='0160 0408 0274 0700 0054 0349 0257 0817 0544 0795'.split(); new=[]
for r in range(n):
    g=['%s 4400 a40=99 a60=99 bench=ind arm=%s rec=1 hi=%s lo=0.25 up=%s eng=el4'%(k,a,h,u) for k in ids for a,h,u in (('h11','1.1','.107'),('std','2.6','.34'))]; random.shuffle(g); new+=g
L=[l for l in open(q).read().split('\n') if l.strip() and 'bench=ind ' not in l]; open(q+'.tmp','w').write('\n'.join(new+L)+'\n'); os.replace(q+'.tmp',q); print('ind lines',len(new),'CPU h %.0f'%(len(new)*4400/3600),'| rest of the queue',len(L))
