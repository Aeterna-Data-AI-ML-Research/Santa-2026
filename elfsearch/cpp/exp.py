"""exp.py WORKERS SECS ids his [los] [ages] : grid of runs from the current best; reports min length seen and schedulability."""
import sys,subprocess,random,time
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
B=rd('/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/best.csv')
W,secs=int(sys.argv[1]),float(sys.argv[2]); ids=sys.argv[3].split(','); his=[float(x) for x in sys.argv[4].split(',')]
los=[float(x) for x in (sys.argv[5] if len(sys.argv)>5 else '.2').split(',')]; ages=[int(x) for x in (sys.argv[6] if len(sys.argv)>6 else '10').split(',')]
def go(j):
    k,hi,lo,age=j; k='scored_'+k; p=P[k]; b=B[k]; pr=launch(p,b,secs,random.randrange(10**9),hi,lo,.25,len(b)+1,age); o=pr.stdout.read(); pr.wait()
    o=o.decode() if isinstance(o,bytes) else o; L=o.split('\n'); e=[l for l in L if l[:1]=='E'][-1]; V=[l.split() for l in L if l[:1]=='V']
    r=''
    if V:
        v=min(V,key=lambda f:int(f[2])); q=to_prog(p,list(map(int,v[3:])),60); r=f' set {v[2]} sched {len(q) if q else None}'
        if q and len(q)<len(b) and is_valid(p,q): open('wins_exp.jsonl','a').write(json.dumps({'id':k,'old':len(b),'new':len(q),'p':q})+'\n'); r+=' WIN'
    print(time.strftime('%H:%M:%S'),k,len(b),'hi',hi,'lo',lo,'age',age,e[e.index('best'):][:150],r,flush=True)
with ThreadPoolExecutor(W) as ex: list(ex.map(go,[(k,h,l,a) for h in his for l in los for a in ages for k in ids]))
