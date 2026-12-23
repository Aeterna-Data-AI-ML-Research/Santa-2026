"""rough.py WORKERS SECS arms [n]: from rough starting programs, excess over the best known length (%). arm = bin:hi:lo:rb:age"""
import os,sys,random,statistics as st
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; N=rd(S+'live/best.csv'); import glob
R0={r['id']:json.loads(r['program']) for r in csv.DictReader(open(glob.glob(S+'p22/ds_fleongg*/starts.csv')[0]))}
W,secs=int(sys.argv[1]),float(sys.argv[2]); arms=sys.argv[3].split(','); n=int(sys.argv[4]) if len(sys.argv)>4 else 10
ids=[k for k in R0 if is_valid(P[k],R0[k]) and 3.9<=len(N[k])/len(set(P[k].targets)-P[k].start_set)<=6.5 and 45<=len(N[k])<=200]; random.Random(11).shuffle(ids); ids=ids[:n]
SD=int(os.environ.get('SEED',77))
def go(j):
    a,k=j; b,hi,lo,rb,age=a.split(':'); v=[x for x in dict.fromkeys(replay(P[k],R0[k])) if x not in P[k].start_set]
    e=[x for x in launch_x(P[k],v,[],secs,SD,float(hi),float(lo),float(rb),1,int(age),0,b.split('@')[0],dict(zip(('VSA_NM','VSA_PN','VSA_H','VSA_BIG','VSA_Y','VSA_K1','VSA_SLK','VSA_CL','VSA_CAP','VSA_CP'),(b.split('@')[1:] or ['0'])))).stdout.read().split('\n') if x[:1]=='E'][-1].split(); return a,k,100*(int(e[e.index('min')+1])/len(N[k])-1),int(e[e.index('ev')+1])/secs/1000
if __name__=='__main__':
    with ThreadPoolExecutor(W) as ex: Z=list(ex.map(go,[(a,k) for k in ids for a in arms]))
    print('puzzles',[(k[-4:],len(N[k]),len(R0[k])) for k in ids]); base=[z[2] for z in Z if z[0]==arms[0]]
    for a in arms: x=[z[2] for z in Z if z[0]==a]; d=[p-q for p,q in zip(x,base)]; print(a,'excess %.2f%%'%st.mean(x),'vs first %.2f +- %.2f'%(st.mean(d),st.stdev(d)/len(d)**.5),'k ev/s %.0f'%st.mean(z[3] for z in Z if z[0]==a),[round(q,1) for q in x])
