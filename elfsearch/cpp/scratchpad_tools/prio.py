"""prio.py : expected win rate of one plain record-start run, per live record, from all plain runs so far (softness_runs.json, written by softness.py).
Measured 1 Jan (1,769 runs on eq39 / mix30 / mix40 records of 120+ steps):
  eq39, puzzle won a plain run at an earlier record: 9/118 = 7.6 % (does not wear off)      mix40, won before: 5/97 = 5.2 %
  eq39, never won: 17/451 = 3.8 %, the same on runs 1-2 and 3+                               mix30, won before: 0/71
  mix30 / mix40, never won: runs 1-2 at a length 20/448 = 4.5 %, runs 3+ 4/447 = 0.9 %
  other classes (mix50, eq49, eq59, under 120 steps): 0 wins in 400+ runs
Writes prio.json = {id: rate} and prints the groups."""
import json,sys,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
S='/Volumes/pics/kaggle/santa/work/'; B=rd(S+'live/best.csv'); R=json.load(open(S+'softness_runs.json')); Rs=json.load(open(S+'resid.json'))
def cls(k):
    p=P[k]; b=[t.bit_length() for t in p.targets]; m=sum(b)/len(b)
    if Rs[k][1]: return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix%d'%(10*int(m//10))
won=collections.Counter(); 
for key,v in R.items():
    k,L=key.rsplit('_',1)
    if int(L)>=120 and (k not in B or int(L)>len(B[k]) or True): won[k]+=sum(1 for x in v if x<0)
for _f in ('wins.jsonl','fit_wins.jsonl'):      # 2 Jan 11:10: the run logs before 2 Jan are lost, the win records are not
    for _l in open('/Volumes/pics/kaggle/santa/elfsearch/cpp/'+_f):
        _d=json.loads(_l); won[_d['id']]+=_d['old']>=120
pr={}; grp=collections.defaultdict(list)
for k in B:
    L=len(B[k]); c=cls(k); n=len(R.get('%s_%d'%(k,L),[]))
    if L<120 or L>230 or c not in ('eq39','mix30','mix40'): r,g=0.0,'other'
    elif c=='eq39': r,g=(.03,'eq39 won before') if won[k] else (.025,'eq39 never won')   # 2 Jan 11:05: lowered after 0 wins in 243 short runs on 37 eq39 records; 1 Jan 11:00: 7.6 % shrunk with today's 1 win in 49 runs and 50 runs at the class rate
    elif c=='mix40' and won[k]: r,g=.044,'mix40 won before'
    elif c=='mix30' and won[k]: r,g=0.0,'mix30 won before'
    else: r,g=(.045,'mix first two runs') if n<2 else (.009,'mix tried 2+ times')
    pr[k]=r; grp[g].append(k)
json.dump(pr,open(S+'prio.json','w')); json.dump({g:sorted(v) for g,v in grp.items()},open(S+'prio_groups.json','w'))
for g,v in sorted(grp.items(),key=lambda x:-pr[x[1][0]]): print('%-20s %3d records, %.1f %% per run'%(g,len(v),100*pr[v[0]]))
