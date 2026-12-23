"""dett.py versions : same work for each version (fake clock); prints whether the results are identical and the real CPU time"""
import sys,os,json,subprocess,resource
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; A=json.load(open(S+'starts_all.json')); B=rd(S+'best.csv'); V=sys.argv[1].split(','); SEC=sys.argv[2] if len(sys.argv)>2 else '4'
tot={}
for k in ['scored_'+i for i in sys.argv[3].split(',')]:
    for ms in ('0','50'):
        v=A[k][0][3]; n=len(v)+len(P[k].starts)+60; w=3 if n<=192 else 4; res=[]
        for x in V:
            t0=resource.getrusage(resource.RUSAGE_CHILDREN).ru_utime
            o=subprocess.run([f'det/v{x}_{w}',SEC,'7','.3','.08','.8',str(len(B[k])),'10','0'],input=feed_x(P[k],v,[]),capture_output=True,text=True,env={**os.environ,'VSA_DET':'1','VSA_NM':'600','VSA_UP':'.3','VSA_MS':ms}).stdout.split('\n')
            t=resource.getrusage(resource.RUSAGE_CHILDREN).ru_utime-t0; e=[l for l in o if l[:1]=='E'][-1]; res.append((e,t)); tot[x,ms]=tot.get((x,ms),0)+t
        print(k[-4:],'MS',ms,' '.join(f'{x}:{t:.2f}s{"" if e==res[0][0] else " DIFFERENT"}' for x,(e,t) in zip(V,res)),'|',res[0][0][12:70])
print('SUM',{f'{x} MS{m}':round(t,2) for (x,m),t in tot.items()})
