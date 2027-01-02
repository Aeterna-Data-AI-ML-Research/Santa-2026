"""indread.py : batch ind (repeated independent runs): ends against the record per puzzle and arm, wins, chance of an end below the record from mean and spread"""
import re,collections,statistics as st,math
T=collections.defaultdict(lambda:collections.defaultdict(list))
for l in open('/Volumes/pics/kaggle/santa/work/farm/farm.log',errors='replace'):
    m=re.search(r' run (scored_\d+) (\d+) end ([+-]\d+) \[([^\]]*)\]',l)
    if m and 'bench=ind ' in m[4]: T[m[1]][re.search(r'arm=(\w+)',m[4])[1]].append(int(m[3]))
for k,d in sorted(T.items()): print(k,' | '.join('%s %s'%(a,' '.join('%+d'%x for x in v)) for a,v in sorted(d.items())))
for a in ('h11','std'):
    v=[x for d in T.values() for x in d[a]]
    if v: print('%s runs %d, wins %d, level or better %d, mean %+.2f'%(a,len(v),sum(x<0 for x in v),sum(x<=0 for x in v),st.mean(v)))
if not T: print('ind: no runs finished yet')
