import sys,time
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
old=rd(S+'p22/ds_goodpjw2008__santa-2026-dag-lns-programs/frontier_22nov.csv')
k,secs,rb=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]); t=time.time()
q=launch(P[k],old[k],secs,int(sys.argv[4]),float(sys.argv[5]),0.02,rb,len(old[k])); o=q.stdout.read().strip().split('\n'); print(o[-1],'wall',round(time.time()-t,1))
