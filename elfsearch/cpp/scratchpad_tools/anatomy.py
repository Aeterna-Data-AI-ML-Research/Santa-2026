"""anatomy.py : anatomy of our own wins. For every known winning set (Kaggle wins in wins.jsonl, bench wins in live/farm_*.txt, record snapshots) the most similar known
set of the same puzzle that is 1-3 values longer is taken as its start; the change = values removed and values added. Question: what size of move makes a win?"""
import sys,json,glob,os,collections,statistics,csv
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P,replay
csv.field_size_limit(10**9)
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; D='/Volumes/pics/kaggle/santa/elfsearch/cpp/'
sets=collections.defaultdict(dict)   # id -> {frozenset: source}
def add(k,vals,src):
    if k not in P: return
    v=frozenset(int(x) for x in vals)-frozenset(P[k].start_set)
    if v and set(P[k].targets)-set(P[k].start_set)<=v: sets[k].setdefault(v,src)
for l in open(D+'wins.jsonl'):
    try: w=json.loads(l); add(w['id'],replay(P[w['id']],w['p']),'kaggle')
    except Exception: pass
for f in glob.glob(S+'live/farm_scored_*.txt'):
    for l in open(f):
        t=l.split()
        if t[:1]==['V']: add(t[1],t[3:],'bench')
snap=sorted(glob.glob(S+'live/best*.csv')+glob.glob(S+'live/merged_*.csv')+glob.glob(S+'live/base_*.csv')+[S+'gh_pgkm/best_before_merge.csv']+glob.glob(S+'snap/*.csv')+glob.glob(S+'night/*.csv'))
for f in snap:
    try:
        for k,prog in rd(f).items():
            try: add(k,replay(P[k],prog),'snapshot')
            except Exception: pass
    except Exception: pass
print('puzzles with sets',len(sets),'| sets',sum(len(v) for v in sets.values()),'| snapshots read',len(snap))
rows=[]
for k,V in sets.items():
    L=list(V)
    for w in L:
        if V[w]=='snapshot' and False: continue
        best=None
        for q in L:
            d=len(q)-len(w)
            if 1<=d<=3:
                o=len(q&w)
                if best is None or o>best[0]: best=(o,q,d)
        if best and best[0]>=0.5*len(w): rows.append((k,len(w),best[2],len(best[1]-w),len(w-best[1]),V[w],best[1],w))
print('wins with a known start (half or more shared):',len(rows))
rm=[r[3] for r in rows]; 
print('values REMOVED by the winning change: median %d, mean %.1f, quartiles %s'%(statistics.median(rm),statistics.mean(rm),[sorted(rm)[int(len(rm)*q)] for q in (.1,.25,.5,.75,.9)]))
for lim in (2,3,4,6,8,12,16,24,40,10**6): print('  removed <= %-7s %4d wins (%.0f%%)'%(lim if lim<10**6 else 'any',sum(1 for x in rm if x<=lim),100*sum(1 for x in rm if x<=lim)/len(rm)))
for src in ('kaggle','bench','snapshot'):
    x=[r[3] for r in rows if r[5]==src]
    if x: print('  source %-8s wins %3d  median removed %d  share with <=6 removed %.0f%%'%(src,len(x),statistics.median(x),100*sum(1 for y in x if y<=6)/len(x)))
by=collections.defaultdict(list)
for r in rows: by[(r[2])].append(r[3])
for d in sorted(by): print('  step size %d: wins %d, median removed %d'%(d,len(by[d]),statistics.median(by[d])))
json.dump([[r[0],r[1],r[2],sorted(r[6]-r[7]),sorted(r[7]-r[6]),r[5]] for r in rows],open(S+'anatomy.json','w'))
