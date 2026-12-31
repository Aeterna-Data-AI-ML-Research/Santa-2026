"""regprof.py : live-register profile of the record programs by class: peak, steps at the peak, steps at 47+."""
import sys,json,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
B=rd(S+'live/best.csv'); R=json.load(open(S+'resid.json'))
def cls(k):
    p=P[k]; b=[t.bit_length() for t in p.targets]; m=sum(b)/len(b)
    if R[k][1]: return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix%d'%(10*int(m//10))
def profile(p,prog):
    # live registers after each step: a register is live if its current content is read later before being overwritten
    n=len(prog); live=[0]*n; need=set()
    for t in range(n-1,-1,-1):
        op,a,b,d=prog[t]; need.discard(d); live[t]=len(need)+1; need.add(a); need.add(b)
    return live
T=collections.defaultdict(list); out={}
for k in sorted(B):
    lv=profile(P[k],B[k]); pk=max(lv); T[cls(k)].append((pk,sum(1 for x in lv if x==pk),sum(1 for x in lv if x>=47),len(lv))); out[k]=lv
json.dump(out,open(S+'regprof.json','w'))
print('class  puzzles | records with peak 48 | 46-47 | <46 | mean steps at 47+ (share of program) among peak-48 records')
for c in sorted(T):
    v=T[c]; a=[x for x in v if x[0]>=48]; print('%-6s %4d | %4d | %4d | %4d | %s'%(c,len(v),len(a),sum(1 for x in v if 46<=x[0]<48),sum(1 for x in v if x[0]<46),'%.0f (%.0f%%)'%(sum(x[2] for x in a)/len(a),100*sum(x[2] for x in a)/sum(x[3] for x in a)) if a else '-'))
