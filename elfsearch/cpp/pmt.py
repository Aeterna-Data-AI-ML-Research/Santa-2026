import json,sys
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; B=rd(S+'best.csv'); A=json.load(open(S+'starts_all.json'))
def go(k): return k,[l for l in launch_x(P[k],A[k][0][3],[],8,5,.2,.1,.8,len(B[k]),10,0,'vsz',{'VSA_NM':'600','VSA_UP':'.1','VSA_PW':'0','VSA_PM':'1'}).stdout.read().split('\n') if l[:2] in ('PM','E ')]
with ThreadPoolExecutor(2) as ex:
    for k,l in ex.map(go,['scored_0174','scored_0105','scored_0038','scored_0193']): print(k,l[0],'|',l[1][12:200])
