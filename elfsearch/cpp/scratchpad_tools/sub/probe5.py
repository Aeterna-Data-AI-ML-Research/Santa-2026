"""probe3.py NAME 'VAR=val VAR=val' [ids] : for every target of a strong record with a private chain of 2+ values, ask the rebuild move (VSA_FX) for plans.
Prints per puzzle: chains, regenerated (a plan no longer than the chain, or the chain itself), strictly shorter; and each missed chain as the record builds it."""
import sys,subprocess,os,json
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
from lns import derive
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
name=sys.argv[1]; extra=dict(x.split('=') for x in sys.argv[2].split()) if len(sys.argv)>2 and sys.argv[2] else {}
ids=sys.argv[3].split(',') if len(sys.argv)>3 else ['0335','0386','0571','0670','0849']
B=rd(S+'live/best.csv'); SEEDS=int(os.environ.get('SEEDS',6))
ENV={**os.environ,'VSA_NM':'600','VSA_UP':'0','VSA_K1':'100','VSA_RL':'0',**extra}
def how(z,a,b):
    for nm,f in (('+',lambda u,v:u+v),('-',lambda u,v:u-v),('*',lambda u,v:u*v),('/',lambda u,v:u//v if v and u%v==0 else None)):
        if f(a,b)==z: return nm
        if f(b,a)==z: return nm+'r'
    return '?'
tot=[0,0,0]; out=open(S+'sub/probe5_%s.txt'%name,'w')
for a in ids:
    k='scored_'+a; p=P[k]; order,par=derive(p,B[k]); t=sorted(set(p.targets)); n=len(order)+len(p.starts)+60; w=3 if n<=192 else 4 if n<=256 else 5
    line=' '.join(map(str,[k,p.limit,len(p.starts),*p.starts,len(t),*t,len(order),*order]))+'\n'; c=[0,0,0]
    CH={}
    for T in order:
        best=None; rm=None; k0=0
        for sd in range(SEEDS):
            o=subprocess.run([S+'sub/'+os.environ.get('BIN','vdp')+'%d'%max(w,4),'1',str(sd+1),'0.3','0.3','.8',str(len(order)),'10','0'],input=line,capture_output=True,text=True,env={**ENV,'VSA_FX':str(T)}).stdout
            for l in o.splitlines():
                if l[:3]=='PR ': rm=[int(x) for x in l.split('|')[0].split()[1:]]
                if l[:3]=='PH ':
                    f=l.split(); k0=int(f[1]); s=[int(x) for x in f[5:]]
                    if s: m=min(s); m=k0 if m==99 and min(s)==99 and all(x==99 for x in s[:1]) else m; best=m if best is None else min(best,m)
        if not rm or len(rm)<2: continue
        key=frozenset(rm); e=CH.setdefault(key,[99,[]]); e[0]=min(e[0],best if best is not None else 99); e[1].append(T)
    for key,(best,Ts) in CH.items():
        rm=sorted(key); T=Ts[0]
        c[0]+=1
        if best<=len(rm): c[1]+=1
        if best<len(rm): c[2]+=1
        if best>len(rm):
            R=set(rm); d=[]
            for z in rm+[T]:
                if z not in par: d.append('%db:start?'%z.bit_length()); continue
                x,y=par[z]; d.append('%s%d=%s%d%s%s%d'%('T' if z==T else 'p',z.bit_length(),'p' if x in R else 'T' if x in t else 'k',x.bit_length(),how(z,x,y),'p' if y in R else 'T' if y in t else 'k',y.bit_length()))
            def ex(z,top=True):
                if z not in R and not top: return 'k'
                if z not in par: return 'k'
                x,y=par[z]; o=how(z,x,y).rstrip('r'); l,r=ex(x,False),ex(y,False)
                if l=='k' and r=='k': return 'P'
                l,r=sorted([l,r],key=lambda q:(-len(q),q)) if o in '+*' else (l,r)
                return '('+l+o+r+')'
            out.write('%s k=%d x%d %s | %s || X=%s\n'%(a,len(rm),len(Ts),''.join('T' if z in t else 'v' for z in Ts),' ; '.join(d),' | '.join(ex(z) for z in Ts))); out.flush()
    print(name,a,'chains %d regenerated %d shorter %d'%tuple(c),flush=True)
    for i in range(3): tot[i]+=c[i]
print(name,'ALL chains %d regenerated %d (%.0f%%) shorter %d'%(tot[0],tot[1],100*tot[1]/max(1,tot[0]),tot[2]))
