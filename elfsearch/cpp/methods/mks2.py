"""mks2.py : home queue after 2 Jan 11:00. Batch s2: every record of eq39 / mix30 / mix40 (120-230 steps) gets ONE full run (2,200 s, arm=full) and TWO short runs (880 s, same cooling cut at 40 %, arm=c25): a paired comparison on real records that also spreads the work.
Least-tried puzzles first (runs since the rebuild, Kaggle rounds 45 and 46), classes mixed. The old s1 lines (ranked by class, same few puzzles again and again) leave the queue; backup farm/queue_before_s2.txt"""
import sys,json,re,os,random,collections,glob,shutil
S='/Volumes/pics/kaggle/santa/work/'; G=json.load(open(S+'prio_groups.json')); q=S+'farm/queue.txt'; shutil.copyfile(q,S+'farm/queue_before_s2.txt'); random.seed(3)
ids=[k for g,v in G.items() if g!='other' for k in v]; n=collections.Counter()
for l in open(S+'farm/farm.log',errors='replace'):
    m=re.search(r' run (scored_\d+) \d+ end [+-]\d+ \[([^\]]*)\]',l)
    if m and 'rec=1' in m[2]: n[m[1]]+=1
for f in glob.glob(S+'r45logs/s*.txt'):
    for m in re.finditer(r'\brunf? (scored_\d+) \d+ [^\n"]*?min \d+',open(f,errors='replace').read()): n[m[1]]+=1
for o in json.load(open(S+'plan_r46.json'))['order'][:2]:
    for k in o: n[k]+=1
random.shuffle(ids); ids.sort(key=lambda k:n[k]); new=[]
for i in range(0,len(ids),8):      # blocks of 8 puzzles, their 24 runs shuffled
    b=[]
    for k in ids[i:i+8]: b+=['%s 2200 a40=99 a60=99 rec=1 bench=s2 arm=full hi=0.68 lo=0.25 up=.0375 eng=el3'%k[-4:]]+['%s 880 a40=99 a60=99 rec=1 bench=s2 arm=c25 hi=0.68 lo=0.25 up=.0375 eng=el3 env=VSA_STRETCH:2.5'%k[-4:]]*2
    random.shuffle(b); new+=b
L=[l for l in open(q).read().split('\n') if l.strip()]; R=[l for l in L if 'bench=s1 ' not in l and 'bench=f1 ' not in l]; open(q+'.tmp','w').write('\n'.join(R+new)+'\n'); os.replace(q+'.tmp',q)
print('puzzles',len(ids),'tries so far',sorted(collections.Counter(n[k] for k in ids).items()),'| lines',len(L),'->',len(R)+len(new),'CPU h %.0f'%(sum(int(l.split()[1]) for l in new)/3600))
