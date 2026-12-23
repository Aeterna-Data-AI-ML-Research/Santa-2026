"""Population annealing: R copies cool through stages; after each stage, resample by shrunk length."""
import sys,math,random,json
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
LV=[2.5,1.6,1.1,.8,.6,.45,.33,.25]
def stage(k,v,secs,hi,lo,rb,best,seed,binr='vsz'):
    o=launch_x(P[k],v,[],secs,seed,hi,lo,rb,best,10,0,binr,{'VSA_STAGE':'1','VSA_FLAT':'1'}).stdout.read().split('\n')
    S=[x.split() for x in o if x[:1]=='S']; V=[x.split() for x in o if x[:1]=='V']
    return (int(S[-1][2]),list(map(int,S[-1][3:]))) if S else (len(v),v),[(int(x[2]),list(map(int,x[3:]))) for x in V]
def pop(ex,k,v,R,cpu,rb,best,rng,beta=.7,lv=LV,log=None):
    secs=cpu/(R*(len(lv)-1)); st=[(len(v),v)]*R; out=[]
    for i in range(len(lv)-1):
        fs=[ex.submit(stage,k,x[1],round(secs,2),lv[i],lv[i+1],rb,best,rng.randrange(1,10**9)) for x in st]; st=[]
        for f in fs: a,V=f.result(); st.append(a); out+=V
        m=min(x[0] for x in st); w=[math.exp(-beta*(x[0]-m)) for x in st]
        if log is not None: log.append(sorted(x[0] for x in st))
        u=rng.random(); T=sum(w); c=0; j=0; new=[]   # systematic resampling
        for q in range(R):
            t=(q+u)*T/R
            while c+w[j]<t: c+=w[j]; j+=1
            new.append(st[j])
        st=new
    return min(x[0] for x in st),out
if __name__=='__main__':
    L='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; O,N=rd(L+'best_124125.csv'),rd(L+'best.csv')
    W,R,cpu,reps=int(sys.argv[1]),int(sys.argv[2]),float(sys.argv[3]),int(sys.argv[4]); ids=['scored_'+x for x in sys.argv[5].split(',')]; rng=random.Random(7)
    with ThreadPoolExecutor(W) as ex:
        for k in ids:
            v=[x for x in dict.fromkeys(replay(P[k],O[k])) if x not in P[k].start_set]; r=[]
            for _ in range(reps): lg=[]; m,o=pop(ex,k,v,R,cpu,.25,len(O[k])+1,rng,log=lg); r.append(min([m]+[x[0] for x in o])-len(N[k]))
            print(k,'old',len(O[k])-len(N[k]),'above today',r,'last run stages',[(x[0],x[len(x)//2],x[-1]) for x in lg],flush=True)
