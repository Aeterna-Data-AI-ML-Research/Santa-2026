"""shape.py WORKERS SECS SEEDS ids HI:LO.. : cooling-range test. Every arm starts from the same molten set (40 s at s=6), so a cooler start cannot remember the record"""
import sys,json,os,statistics as st
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; B=rd(S+'best.csv'); A=json.load(open(S+'starts_all.json'))
W,T,N=int(sys.argv[1]),float(sys.argv[2]),int(sys.argv[3]); ids=['scored_'+x for x in sys.argv[4].split(',')]; arms=sys.argv[5:]
BASE={'VSA_NM':'600','VSA_STAGE':'1','VSA_UP':'.6','VSA_PW':'2','VSA_RL':'0','VSA_TR':'1'}; M={}
def melt(j):
    k,q=j; o=launch_x(P[k],A[k][0][3],[],40,70+q,6,6,.8,len(B[k]),10,0,'vsr',{**BASE,'VSA_FLAT':'1'}).stdout.read().split('\n'); z=[l.split() for l in o if l[:2]=='S ']; M[j]=list(map(int,z[-1][3:]))
def go(j):
    a,k,q=j; hi,lo=map(float,a.split(':')); n=len(B[k]); o=launch_x(P[k],M[k,q],[],T,300+q,hi,lo,.8,n,10,0,'vsr',BASE).stdout.read().split('\n')
    m=int([l.split() for l in o if l[:2]=='S '][-1][2]); print(a,k,q,m-n,flush=True)
    for l in o:
        if l[:2]=='V ' and int(l.split()[2])<n: open(HERE+'/shape_wins.txt','a').write(l+'\n')
    return a,k,q,m-n
with ThreadPoolExecutor(W) as ex:
    J=[(k,q) for q in range(N) for k in ids]; list(ex.map(melt,J)); print('molten above record',st.mean(len(M[k,q])-len(B[k]) for k,q in J),flush=True); R=list(ex.map(go,[(a,)+j for j in J for a in arms]))
E={(a,k,q):m for a,k,q,m in R}
for a in arms:
    d=[E[(a,)+j]-E[(arms[0],)+j] for j in J]; print('SUM',a,'above record %.2f'%st.mean(E[(a,)+j] for j in J),'against first arm %+.2f +- %.2f'%(st.mean(d),st.stdev(d)/len(d)**.5))
