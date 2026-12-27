"""trace.py WORKERS SECS id:HI[,...] [KEY=V..] : trace of melt-and-cool runs: length while cooling and how much of the start survives"""
import sys,json
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; B=rd(S+'best.csv'); A=json.load(open(S+'starts_all.json')); X=dict(x.split('=') for x in sys.argv[4:]); eng=X.pop('ENG','vsr'); LO=float(X.pop('LO',.08)); RB=float(X.pop('RB',.8))
def go(j):
    k,hi=j.split(':'); k='scored_'+k; v=A[k][0][3]; n=len(B[k])
    o=launch_x(P[k],v,[],float(sys.argv[2]),5,float(hi),LO,RB,n,10,0,eng,{'VSA_NM':'600','VSA_STAGE':'1','VSA_UP':'.6','VSA_PW':'2','VSA_RL':'0','VSA_TR':'1',**X}).stdout.read().split('\n')
    z=[l.split() for l in o if l[:2]=='S ']; e=set(map(int,z[-1][3:])); T=set(P[k].targets); s=set(v)-T; b=set(replay(P[k],B[k]))-T-P[k].start_set; e-=T
    tr=[(l.split()[2],l.split()[4],l.split()[8],l.split()[10]) for l in o if l[:3]=='TR ']
    return f'{k} record {n} start {len(v)} hi {hi}: end {z[-1][2]} | kept from start {len(e&s)}/{len(s)}, in common with record {len(e&b)}/{len(b)}\n   s:shrunk length '+' '.join(f'{a}:{c}' for a,_,c,_ in tr[::2])
with ThreadPoolExecutor(int(sys.argv[1])) as ex:
    for r in ex.map(go,sys.argv[3].split(',')): print(r,flush=True)
