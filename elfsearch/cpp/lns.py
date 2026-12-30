"""lns.py : partial re-solve of a record (large-neighbourhood search with the unchanged engine).

A group D of targets is chosen; every value of the record that only D needs (the group's private cone) is dropped, and the engine solves D again
from scratch with ALL kept values as free start values. The sub-problem is small, so a short run cools it well; a result smaller than the old cone
is a shorter program for the whole puzzle (kept values + new cone), which fit.py then places in 48 registers.

  python3 lns.py make ID G MODE SEED      -> one engine input line on stdout, a meta line (JSON) on stderr
  python3 lns.py run  ID G MODE SEED SECS [HI] [UP]   -> runs it, prints the result, appends V lines for fit.py to lns_sets.txt when shorter
MODE: priv (targets with the largest private cones), rand, tail (last in program order), near (one random target and those sharing most with it)
"""
import sys,json,random,subprocess,os,collections
from run_vsa import rd,P,HERE
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
ENV={'VSA_NM':'600','VSA_STAGE':'1','VSA_PW':'2','VSA_RL':'0','VSA_TR':'1'}
def derive(p,prog):
    """values in program order with their first derivation"""
    reg={i:s for i,s in enumerate(p.starts)}; par={}; order=[]; S0=set(p.starts)
    for op,a,b,d in prog:
        x,y=reg[a],reg[b]; z=x+y if op=='+' else x-y if op=='-' else x*y if op=='*' else x//y
        reg[d]=z
        if z not in par and z not in S0: par[z]=(x,y); order.append(z)
    return order,par
def make(k,g,mode,seed,B=None):
    p=P[k]; prog=(B or rd(S+'live/best.csv'))[k]; order,par=derive(p,prog); T=[t for t in order if t in set(p.targets)]; rng=random.Random(seed)
    need=collections.defaultdict(set)
    for z in reversed(order):
        if z in p.targets: need[z].add(z)
        for u in par[z]:
            if u in par: need[u]|=need[z]
    priv=collections.Counter()
    for z in order:
        if len(need[z])==1: priv[next(iter(need[z]))]+=1
    free=[t for t in T if len(need[t])==1]            # targets no other target is built from
    if mode=='priv': D=sorted(free,key=lambda t:(-priv[t],rng.random()))[:g]
    elif mode=='rand': D=rng.sample(free,min(g,len(free)))
    elif mode=='tail': D=free[-g:]
    else:                                            # near: a seed target and the targets that share the most values with it
        t0=rng.choice(free); sh=collections.Counter()
        for z in order:
            if t0 in need[z] and len(need[z])<=max(3,g//2):
                for t in need[z]: sh[t]+=1
        D=[t0]+[t for t,_ in sh.most_common() if t!=t0 and t in free][:g-1]
        for t in sorted(free,key=lambda t:rng.random()):
            if len(D)>=g: break
            if t not in D: D.append(t)
    Ds=set(D); cone=[z for z in order if need[z] and need[z]<=Ds]; cs=set(cone); keep=[z for z in order if z not in cs]
    starts=list(p.starts)+keep; tg=sorted(Ds)
    line=' '.join(map(str,[k,p.limit,len(starts),*starts,len(tg),*tg,len(cone),*cone]))
    return line,{'id':k,'mode':mode,'g':len(tg),'cone':len(cone),'keep':len(keep),'record':len(order),'targets':tg,'keepvals':keep}
def run(k,g,mode,seed,secs,hi=5.0,up='.6',out=None):
    line,m=make(k,g,mode,seed); n=m['cone']+m['keep']+len(P[k].starts)+60; w=3 if n<=192 else 4 if n<=256 else 5 if n<=320 else 6 if n<=384 else 7
    r=subprocess.run(['nice','-n','15',HERE+'/vslow%d'%w,str(secs),str(seed),str(hi),'0.25','.8',str(m['cone']),'10','0'],input=line+'\n',capture_output=True,text=True,env=dict(os.environ,**ENV,VSA_UP=up)).stdout
    best=m['cone']; vals=None; tr=[]
    for l in r.splitlines():
        a=l.split()
        if a and a[0] in ('V','S') and int(a[2])<best: best=int(a[2]); vals=a[3:]
        if a and a[0]=='TR': tr.append((a[2],a[10]))
    e=[l for l in r.splitlines() if l.startswith('E ')]
    res={'id':k,'mode':mode,'g':m['g'],'cone':m['cone'],'new':best,'gain':m['cone']-best,'secs':secs,'seed':seed,'trace':' '.join('%s:%s'%t for t in tr[::4]),'end':e[0].split('|')[0] if e else r[-200:]}
    if vals:
        allv=[str(x) for x in m['keepvals']]+vals
        open(out or HERE+'/lns_sets.txt','a').write('V %s %d %s\n'%(k,len(allv),' '.join(allv)))
    return res
if __name__=='__main__':
    a=sys.argv; k='scored_'+a[2][-4:]
    if a[1]=='make':
        line,m=make(k,int(a[3]),a[4],int(a[5])); print(line); m.pop('keepvals'); print(json.dumps(m),file=sys.stderr)
    else:
        res=run(k,int(a[3]),a[4],int(a[5]),int(a[6]),float(a[7]) if len(a)>7 else 5.0,a[8] if len(a)>8 else '.6'); print(json.dumps(res))
