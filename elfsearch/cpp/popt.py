"""popt.py WORKERS UNIT REPS ids : same CPU per puzzle, single long run against tournaments (20 units each)"""
import sys,random,collections,statistics as st
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; W,U,R=int(sys.argv[1]),float(sys.argv[2]),int(sys.argv[3]); ids=['scored_'+x for x in sys.argv[4].split(',')]; BIN=os.environ.get('BIN','vsq'); SD=int(os.environ.get('SEED','0'))
B=rd(S+'best.csv'); RG=json.load(open(S+'rough.json')); ex=ThreadPoolExecutor(W); out=open('short_wins.txt','a')
def run(k,v,secs,seed,up,pw):
    o=launch_x(P[k],v,[],secs,seed,.6,.1,.8,len(B[k]),10,0,BIN,{'VSA_NM':'600','VSA_UP':str(up),'VSA_PW':str(pw),'VSA_STAGE':'1'}).stdout.read().split('\n')
    for x in o:
        if x[:2]=='V ' and int(x.split()[2])<len(B[k]): out.write(x+'\n'); out.flush()
    e=[x for x in o if x[:1]=='E'][-1].split(); z=[x.split() for x in o if x[:2]=='S ']; return int(e[e.index('min')+1]),(list(map(int,z[-1][3:])) if z else v)
def tour(k,r,plan,up,pw):   # plan: [(runs, keep, units)]
    g=random.Random(f'{k}{r}{SD}'); n0=0; pop=None; best=999; hist=[]
    for i,(n,keep,u) in enumerate(plan):
        st0=[g.choice(RG[k]) for _ in range(n)] if pop is None else [pop[j%len(pop)][1] for j in range(n)]
        f=[ex.submit(run,k,v,u*U,SD*1000+r*100+i*20+j,up,pw) for j,v in enumerate(st0)]; pop=sorted((x.result() for x in f),key=lambda x:x[0])[:keep]; best=min(best,pop[0][0]); hist.append(best)
    return best,hist
PL={'single':([(1,1,20)],.3,2),'eight-then-best':([(8,3,1),(6,1,1),(3,1,2)],.3,2),'four-then-best':([(4,1,2),(4,1,2),(2,1,2)],.3,2),'eight const':([(8,3,1),(6,1,1),(3,1,2)],.15,0)}
with ThreadPoolExecutor(40) as co: Z={(a,k,r):co.submit(tour,k,r,*PL[a]) for r in range(R) for k in ids for a in PL}; Z={q:f.result() for q,f in Z.items()}
f=None
for a in PL:
    e=[100*(Z[a,k,r][0]/len(B[k])-1) for k in ids for r in range(R)]; f=f or e; d=[x-y for x,y in zip(e,f)]
    print('%-18s excess %.2f%% vs single %.2f +- %.2f'%(a,st.mean(e),st.mean(d),st.stdev(d)/len(d)**.5),{k[-4:]:[Z[a,k,r][0]-len(B[k]) for r in range(R)] for k in ids},[Z[a,ids[0],0][1],Z[a,ids[-1],0][1]])
