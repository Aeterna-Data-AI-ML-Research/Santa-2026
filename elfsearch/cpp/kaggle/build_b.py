"""Benchmark bundle: python3 build_b.py SRC SECS HOURS NPUZ 'name|hi|lo|rb|age|ENV=..,ENV=..' ..."""
import sys,json,os
H=os.path.dirname(os.path.abspath(__file__)); CPP=os.path.dirname(H); sys.path.insert(0,CPP); os.chdir(CPP); A=sys.argv[1:]; sys.argv=['x','1','1','a',A[3]]
from rough import *
J=[]
for k in ids:
    v=[x for x in dict.fromkeys(replay(P[k],R0[k])) if x not in P[k].start_set]; J.append((k,len(N[k]),P[k].limit,list(P[k].starts),sorted(P[k].targets),v))
src=f"SRC={open(A[0]).read()!r}\nJ={J!r}\nARMS={A[4:]!r}\nSECS={float(A[1])}\nHOURS={float(A[2])}\n"+r'''
import subprocess,os,time,random,json,statistics as st
from concurrent.futures import ThreadPoolExecutor
open('v.cpp','w').write(SRC); assert all(b.wait()==0 for b in [subprocess.Popen(['g++','-O3','-march=native','-std=c++20','-w',f'-DWW={w}','v.cpp','-o',f'v{w}']) for w in (3,4,5,6)])
END=time.time()+3600*HOURS; R=[]; print('cpus',os.cpu_count(),'jobs',len(J)*len(ARMS),flush=True)
def go(j):
    rep,a,(k,b,L,s,t,v)=j
    if time.time()+SECS*1.1>END: return
    n,hi,lo,rb,age,env=a.split('|'); w=min(6,max(3,(len(v)+len(s)+50+63)//64)); inp=' '.join(map(str,[k,L,len(s),*s,len(t),*t,len(v),*v,0]))+'\n'
    o=subprocess.run([f'./v{w}',str(SECS),str(77+rep),hi,lo,rb,'1',age,'0'],input=inp,capture_output=True,text=True,env={**os.environ,**dict(x.split('=') for x in env.split(',') if x)}).stdout.split('\n')
    e=[x for x in o if x[:1]=='E'][-1].split(); R.append((a,k,rep,100*(int(e[e.index('min')+1])/b-1))); open('bench.jsonl','a').write(json.dumps(R[-1])+'\n')
with ThreadPoolExecutor(int(os.environ.get('JOBS',4))) as ex: list(ex.map(go,[(r,a,q) for r in range(9) for q in J for a in ARMS]))
B={(k,r):x for a,k,r,x in R if a==ARMS[0]}
for a in ARMS:
    x=[(z,B.get((k,r))) for b,k,r,z in R if b==a]; d=[z-y for z,y in x if y is not None]
    if len(d)>1: print(a,'n',len(x),'excess %.2f'%st.mean(z for z,_ in x),'vs first %.2f +- %.2f'%(st.mean(d),st.stdev(d)/len(d)**.5),flush=True)
'''
open(H+'/run_b.py','w').write(src); print('bytes',len(src))
