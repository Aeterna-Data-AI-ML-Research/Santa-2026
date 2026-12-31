"""alloc1.py : item 1 (which records get the run time). From softness_runs.json (plain record-start runs per puzzle and record length, Kaggle rounds then bench):
(a) win rate by the number of earlier runs at that length, (b) win rate of a run by what the EARLIER runs at that length looked like (all level / some level / none level),
judged run by run (every run after the second is one trial; no split in halves), with Fisher's exact test, (c) how many live records fall in each group now."""
import json,sys,math,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; R=json.load(open(S+'softness_runs.json')); B=rd(S+'live/best.csv')
def fisher(a,b,c,d):   # one-sided: P(at least a wins in the first group)
    n=a+b+c+d; k=a+c; m=a+b; f=lambda x:math.comb(m,x)*math.comb(n-m,k-x)/math.comb(n,k); return sum(f(x) for x in range(a,min(k,m)+1))
pos=collections.Counter(); posw=collections.Counter(); G=collections.Counter(); Gw=collections.Counter()
for key,v in R.items():
    L=int(key.rsplit('_',1)[1])
    if L<120: continue
    for i,x in enumerate(v):
        b='1-2' if i<2 else '3-5' if i<5 else '6-9' if i<9 else '10+'; pos[b]+=1; posw[b]+=x<0
        if i>=2:
            e=[y for y in v[:i] if y>=0]
            if len(e)<2: continue
            lv=sum(1 for y in e if y==0)/len(e); g='all level' if lv==1 else 'none level' if lv==0 else 'some level'; G[g]+=1; Gw[g]+=x<0
            if x<0: break
print('(a) win rate by the run number at that length (records of 120+ steps):')
for b in ('1-2','3-5','6-9','10+'): print('   run %-4s %4d runs %3d wins = %.1f%%'%(b,pos[b],posw[b],100*posw[b]/max(1,pos[b])))
print('(b) win rate of a run by how the earlier runs at that length ended (2+ earlier runs):')
for g in ('all level','some level','none level'): print('   %-10s %4d runs %3d wins = %.1f%%'%(g,G[g],Gw[g],100*Gw[g]/max(1,G[g])))
a=Gw['all level']; b=G['all level']-a; c=Gw['some level']+Gw['none level']; d=G['some level']+G['none level']-c
print('   all level against the rest: %d/%d against %d/%d, Fisher one-sided p = %.3f'%(a,a+b,c,c+d,fisher(a,b,c,d)))
now=collections.Counter(); ids=collections.defaultdict(list)
for key,v in R.items():
    k,L=key.rsplit('_',1)
    if k in B and len(B[k])==int(L) and int(L)>=120 and len(v)>=2 and min(v)>=0:
        lv=sum(1 for y in v if y==0)/len(v); g='all level' if lv==1 else 'none level' if lv==0 else 'some level'; now[g]+=1; ids[g].append((len(v),k))
print('(c) live records of 120+ steps with 2+ runs at the current length and no gain:',dict(now))
json.dump({g:[k for _,k in sorted(v)] for g,v in ids.items()},open(S+'alloc1_groups.json','w'))
