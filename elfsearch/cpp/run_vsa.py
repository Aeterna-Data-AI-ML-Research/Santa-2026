"""Helpers: feed a program to ./vsa, turn emitted value sets into refereed 48-register programs."""
import csv,json,subprocess,sys,os
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch')
from elfsearch.core import load_puzzles,replay,is_valid
from elfsearch.valueset import ValueSet
from elfsearch.bulk import bulk_valueset
from elfsearch.schedule import to_program
csv.field_size_limit(10**9)
P=load_puzzles('/Users/mz/Downloads/puzzles.csv')
HERE=os.path.dirname(os.path.abspath(__file__))
def rd(f): return {r[0]:json.loads(r[1]) for r in list(csv.reader(open(f)))[1:]}
def starts_of(p): return list(getattr(p,'starts'))
def feed(p,prog):
    vals=list(dict.fromkeys(replay(p,prog))); s=starts_of(p); t=[x for x in p.targets]
    vals=[v for v in vals if v not in set(s)]
    return f"{p.id} {p.limit} {len(s)} {' '.join(map(str,s))} {len(t)} {' '.join(map(str,t))} {len(vals)} {' '.join(map(str,vals))}\n"
def width(p,prog):
    n=len(prog)+len(p.starts)+45; return 3 if n<=192 else 4 if n<=256 else 5 if n<=320 else 6
def launch(p,prog,secs,seed,hi,lo,rb,best,age=0):
    q=subprocess.Popen(['nice','-n','15',HERE+'/vsa'+str(width(p,prog)),str(secs),str(seed),str(hi),str(lo),str(rb),str(best),str(age)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
    q.stdin.write(feed(p,prog)); q.stdin.close(); return q
def to_prog(p,vals,tries=60):
    s=starts_of(p); vs=bulk_valueset(p,s+vals,None) if False else None
    vs=ValueSet(p,s+vals)
    return to_program(vs,tries=tries,seed=1,want_peak=False)

def feed_x(p,vals,pool):
    s=starts_of(p); t=list(p.targets); vals=[v for v in vals if v not in set(s)]
    return f"{p.id} {p.limit} {len(s)} {' '.join(map(str,s))} {len(t)} {' '.join(map(str,t))} {len(vals)} {' '.join(map(str,vals))} {len(pool)} {' '.join(map(str,pool))}\n"
def launch_x(p,vals,pool,secs,seed,hi,lo,rb,best,age=10,px=.3,binary='vsa',env=None):
    n=len(vals)+len(p.starts)+60; w=(2 if binary=='vsa' and n<=128 else 3) if n<=192 else 4 if n<=256 else 5 if n<=320 else 6
    q=subprocess.Popen(['nice','-n','15',HERE+'/'+binary+str(w),str(secs),str(seed),str(hi),str(lo),str(rb),str(best),str(age),str(px)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,env={**os.environ,**(env or {})})
    q.stdin.write(feed_x(p,vals,pool)); q.stdin.close(); return q
