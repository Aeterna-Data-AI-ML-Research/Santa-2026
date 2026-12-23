"""recomb.py WORKERS SECS PX HI ids|gap|all : recombine known programs of each puzzle; schedule shorter sets with ./sched; log to recomb.jsonl"""
import sys,json,random,subprocess,time,os
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
L='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'
A=json.load(open(L+'pool.json')); G=[g[0] for g in json.load(open(L+'gaps.json'))]; B={k:len(v) for k,v in rd(L+'best.csv').items()}
W,secs,px,hi=int(sys.argv[1]),float(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4]); ids=G if sys.argv[5]=='gap' else [k for k in P if k not in G] if sys.argv[5]=='rest' else ['scored_'+x for x in sys.argv[5].split(',')]
def fd(k,sets):
    s=starts_of(P[k]); t=list(P[k].targets); return ''.join(' '.join(map(str,[k,P[k].limit,len(s),*s,len(t),*t,len(v),*v]))+'\n' for v in sets)
def fit(k,sets,secs=6,seed=1):
    out=[]
    for l in subprocess.run(['nice','-n','15',HERE+'/sched',str(secs),str(seed)],input=fd(k,sets),capture_output=True,text=True).stdout.split('\n'):
        if l[:1]=='P':
            x=l.split('|')[1].split(); pr=[[x[i],*map(int,x[i+1:i+4])] for i in range(0,len(x),4)]
            if is_valid(P[k],pr): out.append(pr)
    return out
def go(k):
    v=random.choice(A[k]); pool=sorted({x for z in A[k] for x in z}-set(v)); b=B[k]
    if not pool: return
    o=launch_x(P[k],v,pool,secs,random.randrange(10**9),hi,.1,.1,b,10,px,'vsx').stdout.read().split('\n')
    V=sorted((x.split() for x in o if x[:1]=='V'),key=lambda x:int(x[2])); e=[x for x in o if x[:1]=='E'][-1].split(); mn=int(e[e.index('min')+1]); r=''
    if V:
        fs=fit(k,[list(map(int,x[3:])) for x in V[:8]]); open('recomb_sets.jsonl','a').write(json.dumps([k,b,int(V[0][2]),V[0][3:]])+'\n'); r=f' SHORTER SET {V[0][2]} fits {[len(q) for q in fs]}'
        for q in fs:
            if len(q)<B[k]: open('wins_exp.jsonl','a').write(json.dumps({'id':k,'old':B[k],'new':len(q),'p':q})+'\n'); r+=f' WIN {B[k]}->{len(q)}'; B[k]=len(q)
    print(time.strftime('%H:%M:%S'),k,b,'pool',len(pool),'from',len(v),'min',mn,r,flush=True)
if __name__=='__main__':
    random.shuffle(ids)
    with ThreadPoolExecutor(W) as ex: list(ex.map(go,ids))
    print('DONE')
