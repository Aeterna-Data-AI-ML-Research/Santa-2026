"""trq.py WORKERS SECS ids arms : quality during a run = mean trial-shrink length above the record per phase (finer than the final length). arm = bin@hi@KEY=V..."""
import sys,os,json,random,re,statistics as st
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; W,secs=int(sys.argv[1]),float(sys.argv[2]); ids=['scored_'+x for x in sys.argv[3].split(',')]; arms=sys.argv[4:]; B=rd(S+'best.csv'); A=json.load(open(S+'starts_all.json')); sd=int(os.environ.get('SEED','0')); REP=int(os.environ.get('REP','1'))
def go(j):
    a,k,s=j; b,hi,*xx=a.split('@'); x=random.Random(f'{k}{s}{sd}').choices(A[k],[z[2] for z in A[k]])[0]
    o=launch_x(P[k],x[3],[],secs,900+s+sd,float(hi),.08,.8,len(B[k]),10,0,b,{'VSA_NM':'600','VSA_TR':'1','VSA_UP':'.3',**dict(z.split('=') for z in xx)}).stdout.read().split('\n')
    T=[(float(m[1]),float(m[2]),int(m[3])) for l in o for m in [re.match(r'TR s (\S+) n .* shr (\S+) min (\d+)',l)] if m and float(m[2])>0]; n=len(B[k]); e=[l for l in o if l[:1]=='E'][-1].split()
    q=lambda i,j:st.mean(100*(t[1]/n-1) for t in T[i:j]) if T[i:j] else float('nan')
    return a,k,s,[q(1,6),q(6,11),q(11,16),q(16,20)],100*(int(e[e.index('min')+1])/n-1),len(x[3])-n
with ThreadPoolExecutor(W) as ex: Z=list(ex.map(go,[(a,k,s) for s in range(REP) for k in ids for a in arms]))
f=[z for z in Z if z[0]==arms[0]]
for a in arms:
    z=[z for z in Z if z[0]==a]; out=[]
    for i in range(4):
        d=[u[3][i]-v[3][i] for u,v in zip(z,f) if u[3][i]==u[3][i] and v[3][i]==v[3][i]]; m=[u[3][i] for u in z if u[3][i]==u[3][i]]; out.append('%5.2f (%+.2f+-%.2f)'%(st.mean(m),st.mean(d),st.stdev(d)/len(d)**.5 if len(d)>1 else 0))
    print('%-46s'%a,'phase 5-30%',out[0],'30-55%',out[1],'55-80%',out[2],'80-100%',out[3],'| end %.2f'%st.mean(u[4] for u in z))
