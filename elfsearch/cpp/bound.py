"""bound.py : first-moment limit. log2 of the number of value sets with n computed values <= sum log2(c*(s+i)^2) - log2(n!), and the chance to contain the targets
n(n-1).. / prod(density). n* = smallest n where the expected number of programs reaches 1 if targets were random numbers of their size."""
import math,json,statistics as st,collections
from run_vsa import rd,P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; B=rd(S+'live/best.csv'); lb=math.log2
def nstar(p,pen=1.0):
    s=len(p.starts); T=p.targets; m=len(T); need=sum(lb(t)+pen for t in T); acc=0.0; n=0
    while True:
        n+=1; i=s+n-1; acc+=lb(max(1.2,i*(i+1)/2*2.6))-lb(n)          # pairs times about 2.6 legal operations
        if n>=m and acc+sum(lb(n-j) for j in range(m))>=need: return n
if __name__=='__main__':
    R=[]
    for k,p in P.items():
        n=len(B[k]); T=sorted(p.targets); lt=[lb(t) for t in T]; R.append((n-nstar(p),n,nstar(p),st.mean(lt),st.pstdev(lt),len(T),k))
    big=[r for r in R if r[1]>=60]
    print('sum record',sum(r[1] for r in R),'sum random-target limit',sum(r[2] for r in R))
    H=collections.defaultdict(list)
    for r in big: H[min(24,int(r[4]//1.5)*1.5)].append(r)
    print('spread of target bits (sd): puzzles, mean target bits, mean record, mean limit, record-limit')
    for a in sorted(H): x=H[a]; print('  %4.1f %4d %5.1f %6.1f %6.1f %+6.1f'%(a,len(x),*(st.mean(y[i] for y in x) for i in (3,1,2,0))))
    json.dump({r[6]:r[:6] for r in R},open(S+'live/bound.json','w'))
