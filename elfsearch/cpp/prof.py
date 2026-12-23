import json,subprocess,time,re
from run_vsa import *
A=json.load(open('/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/pool.json')); k='scored_0508'
q=launch_x(P[k],A[k][0],[],25,3,1.2,.3,.1,len(A[k][0]),10,0,'vsp'); time.sleep(4)
pid=subprocess.run(['pgrep','-n','-x','vsp4'],capture_output=True,text=True).stdout.strip(); o=subprocess.run(['sample',pid,'8','1'],capture_output=True,text=True).stdout
i=o.find('Sort by top of stack'); print(o[i:i+1100]); print(q.stdout.read().split('\n')[-2][:300])
