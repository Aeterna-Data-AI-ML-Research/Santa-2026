"""grread.py : growth test gr1, FIRST run of each puzzle (repeats caused by the weak-run bug of 1 Jan left out): best of (grown length, end) above the record; rule: polish only if >=3 of 24 within +1"""
import re,collections
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; g={}; c={}; rep=collections.Counter(); bst={}
for l in open(S+'farm/farm.log'):
    if ' x ' in l and 'LA gr1' in l:
        m=re.search(r'x (scored_\d+).*grown (\d+), last cooling .*end (\d+) best (\d+)',l)
        if m: k=m.group(1)[-4:]; d=min(int(m.group(2)),int(m.group(3)))-int(m.group(4)); rep[k]+=1; g.setdefault(k,d); bst[k]=min(bst.get(k,99),d)
    m=re.match(r'\d\d:\d\d run scored_(\d+) \d+ end ([+-]\d+) \[[^\]]*arm=cool bench=gr1',l)
    if m and 'WEAK' not in l: c.setdefault(m.group(1),int(m.group(2)))
b=sorted(set(g)&set(c))
print('grow puzzles',len(g),'within +1:',sum(x<=1 for x in g.values()),'| first run',sorted(g.values()),'| all runs',sum(rep.values()),'best per puzzle',sorted(bst.values()))
print('cool puzzles',len(c),sorted(c.values())); print('paired',len(b),'grow better',sum(g[k]<c[k] for k in b),'equal',sum(g[k]==c[k] for k in b),'mean grow %.1f cool %.1f'%(sum(g[k] for k in b)/max(1,len(b)),sum(c[k] for k in b)/max(1,len(b))))
