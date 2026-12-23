import sys,subprocess,os
from run_vsa import *
from concurrent.futures import ThreadPoolExecutor
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; best=rd(S+'best.csv')
k,secs=sys.argv[1],sys.argv[2]
def f(a):
    exe,age=a; w=width(P[k],best[k]); q=subprocess.run(['nice','-n','15',f'./{exe}{w}',secs,'1','2','0.1','0.3',str(len(best[k])),str(age)],input=feed(P[k],best[k]),capture_output=True,text=True,env={**os.environ,**({'VSA_INC':'1'} if len(sys.argv)>3 else {})}); o=q.stdout.strip().split('\n')[-1].split(); g=lambda n:o[o.index(n)+1]
    return exe,age,'ev/s %.0fk'%(int(g('ev'))/float(secs)/1000),'add/s %.0fk'%(int(g('add'))/float(secs)/1000),'min',g('min'),'end',g('end'),q.stdout[q.stdout.find('TABLE'):][:60] if len(sys.argv)>3 else '',q.stderr[-80:]
with ThreadPoolExecutor(2) as ex:
    for r in ex.map(f,[('new',0),('new',8)] if len(sys.argv)>3 else [('vsa',0),('new',0),('new',3),('new',10)]): print(k,*r)
