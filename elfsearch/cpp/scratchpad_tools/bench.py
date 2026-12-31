"""bench.py NAME : read a test-bench batch from farm.log (queue lines tagged bench=NAME arm=ARM). Per arm: runs, mean end against the record, wins; per puzzle the arms side by side."""
import re,sys,collections,statistics as st
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; name=sys.argv[1]; R=collections.defaultdict(lambda:collections.defaultdict(list)); X=collections.defaultdict(list)
for l in open(S+'farm/farm.log'):
    t=re.search(r'\[(.*?)\]',l)
    if not t or 'bench=%s '%name not in t.group(1)+' ': continue
    arm=re.search(r'arm=(\S+)',t.group(1)); arm=arm.group(1) if arm else '?'
    m=re.match(r'\d\d:\d\d run (\S+) (\d+) end ([+-]\d+)',l)
    if m: R[arm][m.group(1)[-4:]].append(int(m.group(3)))
    m=re.match(r'\d\d:\d\d x (\S+) .*LA plans judged (\d+), with extra droppable (\d+), taken for it (\d+)',l)
    if m: X[arm].append(tuple(map(int,m.groups()[1:])))
arms=sorted(R); ids=sorted({k for a in arms for k in R[a]})
for a in arms:
    d=[x for v in R[a].values() for x in v]
    print('arm %-10s %3d runs, mean end %+.2f, median %+.1f, wins %d'%(a,len(d),st.mean(d),st.median(d),sum(1 for x in d if x<0))+(' | lookahead: judged %d, side gain %d, taken %d'%tuple(map(sum,zip(*X[a]))) if X[a] else ''))
print('puzzle  '+'  '.join('%-18s'%a for a in arms))
for k in ids: print(k+'    '+'  '.join('%-18s'%(' '.join('%+d'%x for x in sorted(R[a].get(k,[])))) for a in arms))
if len(arms)==2:
    d=[st.mean(R[arms[0]][k])-st.mean(R[arms[1]][k]) for k in ids if R[arms[0]].get(k) and R[arms[1]].get(k)]
    if len(d)>1: print('%s minus %s over %d puzzles: mean %+.2f, standard error %.2f'%(arms[0],arms[1],len(d),st.mean(d),st.stdev(d)/len(d)**.5))
