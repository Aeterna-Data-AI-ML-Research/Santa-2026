"""fitwins.py : programs from value sets found by the test scripts (short_wins.txt) and by the searches (live_unfit.jsonl); referees and merges shorter ones"""
import os,sys,json
sys.argv=['hunt.py','0','0']
from hunt import *
B={k:len(v) for k,v in rd(S+'best.csv').items()}; C={}
if os.path.exists('short_wins.txt'):
    for l in open('short_wins.txt'):
        a=l.split()
        if len(a)>3 and int(a[2])<B[a[1]]: C.setdefault(a[1],[]).append((int(a[2]),list(map(int,a[3:]))))
if os.path.exists('live_unfit.jsonl'):
    for l in open('live_unfit.jsonl'):
        u=json.loads(l)
        if u['n']<B[u['id']]: C.setdefault(u['id'],[]).append((u['n'],u['vals']))
for k,v in C.items():
    for n,x in sorted(v,key=lambda z:z[0])[:6]:
        p=sched_fit(k,x,30); ok=bool(p) and save(k,p); print(k,B[k],'->',n,'fits' if p else 'does not fit 48 registers','merged' if ok else '')
        if ok: break
print('checked',sum(map(len,C.values())),'sets')
