import json,re,sys
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; B=rd(S+'best.csv')
def pick(lo,hi): return sorted([k for k in B if lo<=len(B[k])<=hi])[3]
ks=[pick(105,115),pick(145,155),pick(175,185),pick(225,240)]
def go(k):
    v=[x for x in dict.fromkeys(replay(P[k],B[k])) if x not in P[k].start_set]
    o=launch_x(P[k],v,[],20,7,.3,.08,.8,len(B[k]),10,0,'vsv',{'VSA_NM':'600','VSA_UP':'.3','VSA_CY':'10'}).stdout.read().split('\n')
    e=[l for l in o if l[:2]=='E '][-1].split(); g=lambda t:float(e[e.index(t)+1])
    return k,len(B[k]),g('ev')/20,g('rb')/20,g('hit')/max(1,g('rb')),g('acc')/20,int(g('end'))-len(B[k]),int(g('min'))-len(B[k])
with ThreadPoolExecutor(4) as ex:
    for k,n,ev,rb,hr,acc,end,mn in ex.map(go,ks): print('%s length %d: events/s %.0f, rebuilds/s %.0f, plans found per rebuild %.2f, accepted rebuilds/s %.1f, end %+d, min %+d'%(k,n,ev,rb,hr,acc,end,mn))
