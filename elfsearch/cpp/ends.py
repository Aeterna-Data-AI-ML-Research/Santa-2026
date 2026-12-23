"""ends.py WORKERS SEEDS ids 'bin@NM@BIG:hi:lo:rb:secs' ... : final length after cooling minus best known"""
import sys,statistics as st
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
N=rd('/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/best.csv'); W,S=int(sys.argv[1]),int(sys.argv[2]); ids=['scored_'+x for x in sys.argv[3].split(',')]; arms=sys.argv[4:]
def go(j):
    a,k,s=j; b,hi,lo,rb,t=a.split(':'); b,nm,big=b.split('@'); v=[x for x in dict.fromkeys(replay(P[k],N[k])) if x not in P[k].start_set]
    e=[x for x in launch_x(P[k],v,[],float(t.split('/')[0]),500+s,float(hi),float(lo),float(rb),1,10,0,b,{'VSA_NM':nm,'VSA_BIG':big,'VSA_PN':(t+'/1').split('/')[1]}).stdout.read().split('\n') if x[:1]=='E'][-1].split(); return a,k,int(e[e.index('end')+1])-len(N[k])
with ThreadPoolExecutor(W) as ex: Z=list(ex.map(go,[(a,k,s) for s in range(S) for k in ids for a in arms]))
for a in arms: print(a,'mean +%.2f'%st.mean(z[2] for z in Z if z[0]==a),{k[-4:]:sorted(z[2] for z in Z if z[0]==a and z[1]==k) for k in ids},flush=True)
