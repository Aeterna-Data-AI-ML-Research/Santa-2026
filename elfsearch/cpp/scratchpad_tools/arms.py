"""arms.py : farm results per test arm (from farm.log run lines): runs, CPU hours, early stops, ends near the record, wins"""
import re,collections
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/farm/farm.log'
A=collections.defaultdict(lambda:dict(n=0,h=0,stop=0,near=0,win=0,steps=0,ends=[]))
import sys
T=open(S).read()
if len(sys.argv)>1: T=T.split(sys.argv[1])[-1]      # only what follows this marker text
for l in T.splitlines():
    m=re.match(r'(\d\d:\d\d) run (scored_\d+) (\d+) (.*?) seed (\d+) wall (\d+)',l)
    if not m or 'test' in l: continue
    r=m[4]; t=re.search(r'\[(.*?)\]',r); t=t[1] if t else ''
    arm='explore' if 'explore=' in t else ('reheat .5' if 'hi=0.5' in t else 'reheat .9' if 'hi=0.9' in t else 'reheat')+(' walk' if 'walk=' in t else '') if 'reheat' in t else 'xover' if 'xover' in t else 'pool' if 'pool' in t else 'stage1' if 'stage1' in t else 'stage2' if 'stage2' in t else 'hi=1.5' if 'hi=1.5' in t else 'hi=2.6' if 'hi=2.6' in t else 'long' if (int(m[6])>10000 or 'long' in t) else 'standard wide' if 'wide=' in t else 'standard soft' if 'soft=' in t else 'standard'
    a=A[arm]; a['n']+=1; a['h']+=int(m[6])/3600
    if 'stopped' in r: a['stop']+=1
    e=re.search(r'end ([+-]\d+)',r)
    if e:
        e=int(e[1]); a['ends'].append(e)
        if e<0: a['win']+=1; a['steps']-=e
        elif e<=3: a['near']+=1
for k,a in sorted(A.items()):
    print('%-9s runs %3d  CPU h %5.1f  stopped %2d  ends %s  wins %d (%d steps)  steps per 10 CPU h %.2f'%(k,a['n'],a['h'],a['stop'],' '.join('%+d'%e for e in sorted(a['ends'])),a['win'],a['steps'],10*a['steps']/max(a['h'],.01)))
