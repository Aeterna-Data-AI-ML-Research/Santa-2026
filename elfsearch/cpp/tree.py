"""tree.py WORKERS BUDGET SEEDS ids ARM.. : equal CPU per puzzle and arm, shortest set found counts.
ARM single            one cooling 5 -> .25 with the whole budget
ARM multi:K           K independent coolings, budget/K each
ARM tree:K:SB:F       K coolings 5 -> SB share F of the budget; the shortest continues SB -> .25 with the rest"""
import sys,json,statistics as st
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; B=rd(S+'best.csv'); A=json.load(open(S+'starts_all.json'))
W,C,N=int(sys.argv[1]),float(sys.argv[2]),int(sys.argv[3]); ids=['scored_'+x for x in sys.argv[4].split(',')]; arms=sys.argv[5:]
BASE={'VSA_NM':'600','VSA_STAGE':'1','VSA_UP':'.6','VSA_PW':'2','VSA_RL':'0'}; M={}
def run(k,v,t,seed,hi,lo,x={}):
    n=len(B[k]); o=launch_x(P[k],v,[],t,seed,hi,lo,.8,n,10,0,'vsr',{**BASE,**x}).stdout.read().split('\n'); z=[l.split() for l in o if l[:2]=='S '][-1]; m=int(z[2])
    for l in o:
        if l[:2]=='V ' and int(l.split()[2])<n: m=min(m,int(l.split()[2])); open(HERE+'/tree_wins.txt','a').write(l+'\n')
    return m,list(map(int,z[3:]))
def melt(j): k,q=j; M[j]=run(k,A[k][0][3],30,70+q,6,6,{'VSA_FLAT':'1'})[1]
def go(j):
    k,q,a=j; x=a.split(':'); s=1000*(q+1); v=M[k,q]; n=len(B[k])
    if x[0]=='single': m=run(k,v,C,s,5,.25)[0]
    elif x[0]=='multi': K=int(x[1]); m=min(run(k,v,C/K,s+i,5,.25)[0] for i in range(K))
    else:
        K,sb,f=int(x[1]),float(x[2]),float(x[3]); r=[run(k,v,C*f/K,s+i,5,sb) for i in range(K)]; b=min(r,key=lambda z:z[0]); m=min(b[0],run(k,b[1],C*(1-f),s+99,sb,.25)[0])
    print(a,k,q,m-n,flush=True); return j,m-n
J=[(k,q) for q in range(N) for k in ids]
with ThreadPoolExecutor(W) as ex: list(ex.map(melt,J)); R=dict(ex.map(go,[j+(a,) for j in J for a in arms]))
for a in arms:
    d=[R[j+(a,)]-R[j+(arms[0],)] for j in J]; print('SUM %-14s above record %.2f against first arm %+.2f +- %.2f'%(a,st.mean(R[j+(a,)] for j in J),st.mean(d),st.stdev(d)/len(d)**.5))
