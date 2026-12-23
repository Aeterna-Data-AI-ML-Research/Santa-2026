"""cross.py WORKERS SECS SEEDS ids : equal total CPU (4 units of SECS). long = one melted run of 4 units; best4 = best of 4 melted runs of 1 unit;
join = two melted runs of 1 unit, then both value sets together cooled for 2 units; join4 = four runs of .5 unit, two joins of .5, one join of 1"""
import sys,re,statistics as st
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
import json
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; B=rd(S+'best.csv'); A=json.load(open(S+'starts_all.json')); W,secs,N=int(sys.argv[1]),float(sys.argv[2]),int(sys.argv[3]); ids=['scored_'+x for x in sys.argv[4].split(',')]; BIN=sys.argv[5] if len(sys.argv)>5 else 'vsv'
def run(k,v,u,seed,hi,up):
    o=launch_x(P[k],v,[],u*secs*(len(B[k])/110)**1.5,seed,hi,.08,.8,len(B[k]),10,0,BIN,{'VSA_NM':'600','VSA_STAGE':'1','VSA_UP':str(up),'VSA_PW':'2','VSA_CY':'1','VSA_RL':'0'}).stdout.read().split('\n')
    z=[l.split() for l in o if l[:2]=='S '][-1]; return [int(x) for x in z[3:]]
def join(k,a,b,u,seed,hi): return run(k,list(dict.fromkeys(a+b)),u,seed,hi,0)
def go(j):
    arm,k,s=j; g=A[k]; m=lambda i,u:run(k,g[(s+i)%len(g)][3],u,100*s+i,1.5,.6); n=len(B[k])
    if arm=='long': v=m(0,4)
    elif arm=='best4': v=min((m(i,1) for i in range(4)),key=len)
    elif arm[:5]=='join4': h=float(arm[6:]); a=[m(i,.5) for i in range(4)]; v=join(k,join(k,a[0],a[1],.5,7,h),join(k,a[2],a[3],.5,8,h),1,9,h)
    else: h=float(arm[5:]); v=join(k,m(0,1),m(1,1),2,7,h)
    return arm,k,s,100*(len(v)/n-1)
arms=['long','best4','join@.3','join@.8','join4@.5']
with ThreadPoolExecutor(W) as ex: Z=list(ex.map(go,[(a,k,s) for s in range(N) for k in ids for a in arms]))
f={(k,s):e for a,k,s,e in Z if a=='long'}
for a in arms: E=[(e,e-f[k,s]) for b,k,s,e in Z if b==a]; print('%-10s end above record %5.2f%%  vs long %+.2f +- %.2f'%(a,st.mean(x[0] for x in E),st.mean(x[1] for x in E),st.stdev(x[1] for x in E)/len(E)**.5),[round(x[0],1) for x in E])
