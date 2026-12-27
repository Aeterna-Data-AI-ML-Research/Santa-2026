"""inject.py WORKERS SECS SEEDS [PIN=1] [ids|all] : put the hidden shared values of hints.json into the record's value set and let the annealer rebuild around them"""
import sys,json,subprocess,random,os,time,csv,statistics as st
from concurrent.futures import ThreadPoolExecutor
from run_vsa import rd,P,is_valid,replay,HERE
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; B=rd(S+'best.csv'); H=json.load(open(S+os.environ.get('HINTS','hints.json')))
W,secs,N=int(sys.argv[1]),float(sys.argv[2]),int(sys.argv[3]); PIN=int(sys.argv[4]); ids=sys.argv[5:]; ids=sorted(H,key=lambda k:-H[k][0][0]) if ids in ([],['all']) else ['scored_'+x for x in ids]; MAXH=int(os.environ.get('MAXH',3)); HI=os.environ.get('HI','.3')
def rels(a,b,L):
    o=[a+b,abs(a-b),a*b]
    if a and b: o+=[a//b] if a%b==0 else [b//a] if b%a==0 else []
    return [x for x in o if 0<x<=L]
def build(V,c,L):      # values that make c from V in at most 3 steps
    if c in V: return []
    vs=sorted(V); pr={}
    for v in vs:
        for y in rels(c,v,L):
            if y in V: return [c]
    small=[v for v in vs if v<=max(4*c,10**4)]
    for i,a in enumerate(small):
        for b in small[i:]:
            for y in rels(a,b,L): pr.setdefault(y,(a,b))
    for v in vs:
        for y in rels(c,v,L):
            if y in pr: return [y,c]
    for y in list(pr)[:20000]:
        for z in rels(c,y,L):
            if z in pr: return [y,z,c]
    return None
def closed(starts,vals,targets):
    got=set(starts)|{1} if 1 in starts else set(starts); 
    return got
def go(j):
    k,hi,seed=j; p=P[k]; n=len(B[k]); L=p.limit; rec=[x for x in dict.fromkeys(replay(p,B[k])) if x not in p.start_set]; V=set(rec)|p.start_set; sc,g,z,grp=H[k][hi]; ext=[]
    T=set(p.targets); z=sorted(z,key=lambda q:q[2]); ok=0
    def put(x):
        if x not in V: V.add(x); ext.append(x)
    for t,o,c in z:
        b=build(V,c,L) if c>1 else []
        if b is None or abs(o) and abs(o) not in V: continue
        for x in b: put(x)
        if o: put(t-o)
        put(g); ok+=1
    if ok<2: return k,hi,None,n,0,'unbuildable'
    tg=sorted(T|({g} if PIN else set())); vals=rec+ext; w=min(7,max(3,(len(vals)+len(p.starts)+60+63)//64))
    inp=' '.join(map(str,[k,L,len(p.starts),*p.starts,len(tg),*tg,len(vals),*vals]))+'\n'
    o=subprocess.run(['nice','-n','15',f'{HERE}/vsr{w}',str(round(secs*(n/110)**1.5)),str(seed),HI,'.08','.8',str(n),'10','0'],input=inp,capture_output=True,text=True,env={**os.environ,'VSA_NM':'600','VSA_STAGE':'1','VSA_UP':'.3','VSA_PW':'2','VSA_CY':'3'}).stdout.split('\n')
    e=[l for l in o if l[:2]=='E ']; Vs=sorted((l.split() for l in o if l[:2]=='V '),key=lambda q:int(q[2]))
    if not e: return k,hi,None,n,len(ext),'BAD '+o[0][:40]
    m=int(e[0].split()[e[0].split().index('min')+1]); win=''
    for q in Vs[:6]:
        if int(q[2])>=n: break
        inp2=' '.join(map(str,[k,L,len(p.starts),*p.starts,len(T),*sorted(T),int(q[2]),*q[3:]]))+'\n'
        x=subprocess.run(['nice','-n','15',HERE+'/sched','20',str(seed+1)],input=inp2,capture_output=True,text=True).stdout
        if x[:1]=='P':
            f=x.split('|')[1].split(); pr=[[f[i],*map(int,f[i+1:i+4])] for i in range(0,len(f),4)]
            if is_valid(p,pr) and len(pr)<n: win=f'WIN {n} -> {len(pr)}'; open(HERE+'/inject_wins.jsonl','a').write(json.dumps({'id':k,'old':n,'new':len(pr),'p':pr})+'\n'); break
    return k,hi,m,n,len(ext),win or ('unfit %s'%Vs[0][2] if Vs and int(Vs[0][2])<n else '')
if __name__=='__main__':
    J=[(k,h,s) for s in range(N) for k in ids for h in range(min(MAXH,len(H[k])))]; t0=time.time(); D=[]
    with ThreadPoolExecutor(W) as ex:
        for r in ex.map(go,J):
            D.append(r)
            print(*r,flush=True)
    d=[r[2]-r[3] for r in D if r[2] is not None]; print('runs',len(J),'usable',len(d),'min minus record: mean %.2f'%(st.mean(d) if d else 9),'below',sum(x<0 for x in d),'equal',sum(x==0 for x in d),'secs %.0f'%(time.time()-t0))
