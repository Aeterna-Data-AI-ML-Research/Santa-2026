import sys,subprocess,os,re
from run_vsa import *
from concurrent.futures import ThreadPoolExecutor
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; best=rd(S+'best.csv')
def f(a):
    k,secs,seed,hi,lo=a; w=width(P[k],best[k]); o=subprocess.run(['nice','-n','15',f'./new{w}',str(secs),str(seed),str(hi),str(lo),'0.3',str(len(best[k])),'10'],input=feed(P[k],best[k]),capture_output=True,text=True,env={**os.environ,'VSA_TR':'1'}).stdout
    return k,seed,' '.join('%s:%s/%s'%(m[0],m[1],m[2]) for m in re.findall(r's ([\d.]+) n \d+ R \d+ shr ([\d.]+) min (\d+)',o))
with ThreadPoolExecutor(2) as ex:
    for r in ex.map(f,[('scored_0821',30,1,6,.02),('scored_0672',20,1,6,.02),('scored_0672',20,2,6,.02)]): print(*r)
