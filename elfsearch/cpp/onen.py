import sys,time
from run_vsa import *
import run_vsa
_o=subprocess.Popen
def launch_new(*a):
    h=run_vsa.HERE; run_vsa.HERE=h; import re
    run_vsa.subprocess=type('S',(),{'PIPE':subprocess.PIPE,'Popen':staticmethod(lambda c,**k:_o([re.sub('/vsa(.)$',r'/new\1',x) for x in c],**k))}); return run_vsa.launch(*a)
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
import os
old=rd(S+('live/best.csv' if os.environ.get('CUR') else 'p22/ds_goodpjw2008__santa-2026-dag-lns-programs/frontier_22nov.csv'))
k,secs,rb=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]); t=time.time()
q=launch_new(P[k],old[k],secs,int(sys.argv[4]),float(sys.argv[5]),0.02,rb,len(old[k])); o=q.stdout.read().strip().split('\n'); print(*o[-2:],'wall',round(time.time()-t,1))
