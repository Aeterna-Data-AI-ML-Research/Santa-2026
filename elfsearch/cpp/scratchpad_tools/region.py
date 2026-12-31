"""region.py : search confined to a REGION of a program (a group of targets and every value only they need), the rest kept as free start values.
  region.py known SECS SEEDS [HI]          timed test on known wins: for every exact pair of essence3.json the region is the group of targets the winning change
                                           touched; SEEDS reheats of SECS seconds each. A set smaller than the region's cone = the known win (or another) found.
  region.py scan FEED SECS G [HI] [MAXR]   blind scan of a start file: one region per seed target (that target and the G-1 targets sharing most values with it)
Engine = the bench engine (el1) with the standard reheat settings."""
import sys,json,os,random,time,subprocess,collections
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; PAR=int(os.environ.get('PAR','2'))
ENV={'VSA_NM':'600','VSA_STAGE':'1','VSA_UP':os.environ.get('UP','.0375'),'VSA_PW':'2','VSA_RL':'0','VSA_TR':'1'}
def fv(path):
    t=open(path).read().split(); ns=int(t[2]); nt=int(t[3+ns]); nv=int(t[4+ns+nt]); return [int(x) for x in t[5+ns+nt:5+ns+nt+nv]]
def par(v,D,L):
    for a in D:
        for b in (v-a,a-v,v+a):
            if b in D: return (a,b)
        if v%a==0 and v//a in D: return (a,v//a)
        if a*v<=L and a*v in D: return (a,a*v)
        if a%v==0 and a//v in D: return (a,a//v)
    return None
def derive(V,st,L):
    D=set(st); todo=set(V)-D; PR={}; order=[]
    while todo:
        got=[(v,q) for v in todo for q in [par(v,D,L)] if q]
        if not got: return None,None
        for v,q in got: PR[v]=q; D.add(v); order.append(v)
        todo.difference_update(v for v,_ in got)
    return PR,order
def needs(PR,order,tg,st):
    need=collections.defaultdict(set)
    for z in reversed(order):
        if z in tg: need[z].add(z)
        for u in PR[z]:
            if u not in st: need[u]|=need[z]
    return need
def sub(k,A,group):
    p=P[k]; st=set(p.start_set); tg=set(p.targets)-st; A=set(A)-st; PR,order=derive(A,st,p.limit); need=needs(PR,order,tg,st); G=set(group)
    cone=[z for z in order if need[z] and need[z]<=G]; cs=set(cone); keep=[z for z in order if z not in cs]; starts=list(p.starts)+keep; t=sorted(G)
    return ' '.join(map(str,[k,p.limit,len(starts),*starts,len(t),*t,len(cone),*cone]))+'\n',cone,keep
def run(line,cone,nkeep,k,secs,seed,hi):
    n=len(cone)+nkeep+len(P[k].starts)+60; w=3 if n<=192 else 4 if n<=256 else 5
    o=subprocess.run(['nice','-n','10',S+'lw/eng_el1_%d'%w,str(secs),str(seed),str(hi),'0.25','.8',str(len(cone)),'10','0'],input=line,capture_output=True,text=True,env={**os.environ,**ENV}).stdout
    best=len(cone); vals=None; first=None
    for l in o.splitlines():
        a=l.split()
        if a and a[0]=='V' and int(a[2])<best: best=int(a[2]); vals=a[3:]
    return best,vals
if __name__=='__main__':
    a=sys.argv
    if a[1]=='known':
        secs=int(a[2]); ns=int(a[3]); hi=float(a[4]) if len(a)>4 else .68; E=json.load(open(S+'essence3.json')); seen=set(); tot=[0,0]
        for e in E:
            k,fn,m=e[0],e[1],e[8]
            if (k,fn) in seen: continue
            seen.add((k,fn)); A=fv(S+'farm/feeds/'+fn+'.txt'); line,cone,keep=sub(k,A,m['tO']); t0=time.time()
            with ThreadPoolExecutor(PAR) as ex: R=list(ex.map(lambda s: run(line,cone,len(keep),k,secs,s,hi)[0],range(1,ns+1)))
            w=sum(1 for r in R if r<len(cone)); tot[0]+=w; tot[1]+=ns
            print('%s %-14s program %d | region: %d of %d targets, cone %d values (known change: %d out) | %d s runs: %d of %d found a shorter cone | ends %s | %.0f s'%(k[-4:],fn[:14],len(cone)+len(keep),len(m['tO']),m['ntargets'],len(cone),len(m['O']),secs,w,ns,' '.join('%+d'%(r-len(cone)) for r in R),time.time()-t0),flush=True)
        print('known regions, %d s, hi %.2f: %d of %d runs found a shorter cone'%(secs,hi,tot[0],tot[1]))
