import sys,json,subprocess,time
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; A=json.load(open(S+'starts_all.json')); B=rd(S+'best.csv'); k='scored_0105'; ms=sys.argv[1]
import run_vsa
q=launch_x(P[k],A[k][0][3],[],25,5,.3,.08,.8,len(B[k]),10,0,'vsrp',{'VSA_NM':'600','VSA_MS':ms,'VSA_UP':'.3','VSA_DG':'1'}); time.sleep(6); f=S+f'../prof_{ms}.txt'; subprocess.run(['sample',str(q.pid),'8','2','-mayDie','-file',f],capture_output=True); q.kill()
t=open(f).read(); i=t.index('Sort by top of stack'); print('MS',ms,'\n'.join(l[:110] for l in t[i:].split('\n')[1:20]))
