"""bed.py WORKERS SECS SEEDS ids arms : test bed. Every run melts its start and cools down again, so engines are compared on how close to the record they get from nothing. arm = bin@KEY=V..."""
import sys,json,re,statistics as st
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; B=rd(S+'best.csv'); A=json.load(open(S+'starts_all.json')); W,secs,N=int(sys.argv[1]),float(sys.argv[2]),int(sys.argv[3]); ids=['scored_'+x for x in sys.argv[4].split(',')]; arms=sys.argv[5:]
import os
RG=json.load(open(S+'rough.json')); ST={k:[v for v in RG.get(k,[]) if len(v)>=1.08*len(B[k])] if os.environ.get('ROUGH') else [x[3] for x in A[k]] for k in ids}
def go(j):
    a,k,s=j; b,*xx=a.split('@'); rb=float(dict(x.split('=') for x in xx).get('RB',.8)); v=ST[k][s%len(ST[k])]; hi=float(dict(x.split('=') for x in xx).get('HI',1.5)); o=launch_x(P[k],v,[],secs*(len(B[k])/110)**1.5,40+s,hi,.08,rb,len(B[k]),10,0,b,{'VSA_NM':'600','VSA_STAGE':'1','VSA_UP':'.6','VSA_PW':'2','VSA_RL':'0','VSA_TR':'1',**dict(x.split('=') for x in xx)}).stdout.read().split('\n')
    z=[l.split() for l in o if l[:2]=='S ']; T=[float(m[1]) for l in o for m in [re.match(r'TR s \S+ n .* shr (\S+) min',l)] if m]; n=len(B[k]); return a,k,s,100*(int(z[-1][2])/n-1),100*(st.mean(T[11:16])/n-1)
with ThreadPoolExecutor(W) as ex: Z=list(ex.map(go,[(a,k,s) for s in range(N) for k in ids for a in arms]))
f={(k,s):(e,l) for a,k,s,e,l in Z if a==arms[0]}
for a in arms:
    E=[(e,l,e-f[k,s][0],l-f[k,s][1]) for b,k,s,e,l in Z if b==a]; q=lambda i:(st.mean(x[i] for x in E),st.stdev(x[i] for x in E)/len(E)**.5)
    print('%-34s end above record %5.2f%%  vs first %+.2f +- %.2f | level while cooling %5.2f%%  vs first %+.2f +- %.2f'%(a,q(0)[0],*q(2),q(1)[0],*q(3)))
