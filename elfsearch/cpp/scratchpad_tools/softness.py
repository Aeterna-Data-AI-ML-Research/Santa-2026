"""softness.py : does the way a record's plain reheats END predict whether it can be improved? Runs: Kaggle round logs (r*logs, reheat rounds) and bench runs that
started from the record (rec=1), in time order per puzzle. For each puzzle the FIRST half of its runs gives the predictor (share of runs that ended exactly level,
mean end above the start among runs without a gain); the SECOND half gives the outcome (share of runs that ended shorter). Runs are grouped by the record length
at the time, so a gain starts a new group."""
import re,glob,os,collections,statistics,json,sys
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
runs=collections.defaultdict(list)   # (id, start length) -> [end - start] in time order
dirs=sorted(glob.glob(S+'r*logs'),key=lambda d:int(re.search(r'r(\d+)logs',d).group(1)))
for d in dirs:
    for f in sorted(glob.glob(d+'/s*.txt')):
        for m in re.finditer(r'run[f]? (scored_\d+) (\d+) slow single[^"]*?hi 0\.68 [^"]*?min (\d+)',open(f,errors='replace').read()):
            runs[(m.group(1),int(m.group(2)))].append(int(m.group(3))-int(m.group(2)))
nk=sum(len(v) for v in runs.values())
for l in open(S+'farm/farm.log',errors='replace'):
    if ' run ' in l[:12] and 'rec=1' in l and 'hi=0.68' in l and ' WEAK' not in l and 'KICK' not in l and ' wall 2' in l:
        m=re.search(r' run (scored_\d+) (\d+) end ([+-]\d+)',l)
        if m: runs[(m.group(1),int(m.group(2)))].append(int(m.group(3)))
print('record-start reheats: Kaggle %d, bench %d | (puzzle, length) groups %d'%(nk,sum(len(v) for v in runs.values())-nk,len(runs)))
rows=[]
for (k,b),v in runs.items():
    if len(v)<4: continue
    h=len(v)//2; a,c=v[:h],v[h:]; na=[x for x in a if x>=0]
    if not na: continue
    rows.append((sum(1 for x in na if x==0)/len(na),statistics.mean(na),sum(1 for x in a if x<0),len(a),sum(1 for x in c if x<0),len(c),k,b))
print('groups with 4+ runs:',len(rows),'| second-half runs',sum(r[5] for r in rows),'wins',sum(r[4] for r in rows))
print('first half: share of runs ending level -> second half: winning runs / runs')
for lo,hi in ((0,.01),(.01,.34),(.34,.67),(.67,.99),(.99,1.01)):
    R=[r for r in rows if lo<=r[0]<hi]; n=sum(r[5] for r in R); w=sum(r[4] for r in R)
    print('  level share %3.0f%%-%3.0f%%: groups %3d  runs %4d  wins %3d  = %.1f%% per run | groups with a win %d'%(100*lo,100*min(hi,1),len(R),n,w,100*w/max(1,n),sum(1 for r in R if r[4])))
print('first half: mean end above the start (runs without a gain) -> second half')
for lo,hi in ((0,.01),(.01,.5),(.5,1),(1,1.5),(1.5,2.5),(2.5,99)):
    R=[r for r in rows if lo<=r[1]<hi]; n=sum(r[5] for r in R); w=sum(r[4] for r in R)
    print('  mean end +%.1f..+%.1f: groups %3d  runs %4d  wins %3d  = %.1f%% per run'%(lo,min(hi,9),len(R),n,w,100*w/max(1,n)))
print('first half had a win -> second half')
for f in (0,1):
    R=[r for r in rows if (r[2]>0)==bool(f)]; n=sum(r[5] for r in R); w=sum(r[4] for r in R); print('  win in first half: %s  groups %3d runs %4d wins %3d = %.1f%% per run'%('yes' if f else 'no ',len(R),n,w,100*w/max(1,n)))
json.dump({'%s_%d'%(k,b):v for (k,b),v in runs.items()},open(S+'softness_runs.json','w'))
