"""roundread.py N : result of Kaggle round N by notebook, from the saved logs rNlogs/s1..s4.txt: runs, ended shorter / level / +1 / higher, and what each notebook ran
(standard, kick, descent: taken from plan_rN_Q.json when there is one)."""
import sys,re,json,os,collections
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; N=sys.argv[1]
for q in '1234':
    f=S+'r%slogs/s%s.txt'%(N,q)
    if not os.path.exists(f): print('notebook',q,'no log'); continue
    kind='standard'; pf=S+'plan_r%s_%s.json'%(N,q)
    if os.path.exists(pf):
        p=json.load(open(pf)); kind='descent' if 'starts' in p else 'kick %s'%p.get('opt',{}).get('VSA_KICK','?') if p.get('eng')=='vkb' else 'own plan'
    t=open(f,errors='replace').read(); c=collections.Counter(); ids=set(); wins=[]
    for m in re.finditer(r'\brunf? (scored_\d+) (\d+) [^\n"]*?min (\d+)',t):
        d=int(m.group(3))-int(m.group(2)); ids.add(m.group(1)); c['shorter' if d<0 else 'level' if d==0 else '+1' if d==1 else 'higher']+=1
        if d<0: wins.append('%s %s->%s'%(m.group(1)[-4:],m.group(2),m.group(3)))
    n=sum(c.values()); print('notebook %s %-9s runs %3d on %2d puzzles | shorter %d  level %d  +1 %d  higher %d | %s'%(q,kind,n,len(ids),c['shorter'],c['level'],c['+1'],c['higher'],' '.join(wins)))
