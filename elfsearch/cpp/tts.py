"""tts.py WORKERS SECS SEEDS BIN arms ids : from the old (124,125) programs, how close to today's best? arm = hi:lo:rb:age"""
import sys,random,json,subprocess,time
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
L='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; O,N=rd(L+'best_124125.csv'),rd(L+'best.csv')
W,secs,seeds,binr=int(sys.argv[1]),float(sys.argv[2]),int(sys.argv[3]),sys.argv[4]; arms=[tuple(map(float,a.split(':'))) for a in sys.argv[5].split(',')]; ids=['scored_'+x for x in sys.argv[6].split(',')]
def go(j):
    a,k,s=j; hi,lo,rb,age=a; v=[x for x in dict.fromkeys(replay(P[k],O[k])) if x not in P[k].start_set]
    e=[x for x in launch_x(P[k],v,[],secs,1000+s,hi,lo,rb,len(v)+1,int(age),0,binr,{'VSA_NM':'150'}).stdout.read().split('\n') if x[:1]=='E'][-1].split(); return a,k,int(e[e.index('min')+1])-len(N[k]),int(e[e.index('ev')+1])
with ThreadPoolExecutor(W) as ex: R=list(ex.map(go,[(a,k,s) for s in range(seeds) for k in ids for a in arms]))
print('old program is above today by',{k[-4:]:len(O[k])-len(N[k]) for k in ids})
for a in arms: print(a,{k[-4:]:[r[2] for r in R if r[0]==a and r[1]==k] for k in ids},'below old:',sum(r[2]<len(O[r[1]])-len(N[r[1]]) for r in R if r[0]==a),'k ev/s %.0f'%(sum(r[3] for r in R if r[0]==a)/secs/1000/len([1 for r in R if r[0]==a])))
