"""probe2.py FILE id : for each target the generators never regenerate (10 seeds), print the dropped chain as the record builds it."""
import sys,subprocess,os
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
from lns import derive
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
B=rd(sys.argv[1]); k='scored_'+sys.argv[2]; p=P[k]; order,par=derive(p,B[k]); t=sorted(set(p.targets)); V=set(order)|set(p.starts)
line=' '.join(map(str,[k,p.limit,len(p.starts),*p.starts,len(t),*t,len(order),*order]))+'\n'
ENV={**os.environ,'VSA_NM':'600','VSA_UP':'0','VSA_K1':'100','VSA_RL':'0','VSA_MS':'100','VSA_H':'100'}
def how(z,a,b):
    for nm,f in (('+',lambda u,v:u+v),('-',lambda u,v:u-v),('*',lambda u,v:u*v),('/',lambda u,v:u//v if v and u%v==0 else None)):
        if f(a,b)==z: return nm
        if f(b,a)==z: return nm+'r'
    return '?'
for T in t:
    ok=False; rm=None; info=''
    for sd in range(int(os.environ.get('SEEDS',10))):
        o=subprocess.run([S+'sub/vprobe4','1',str(sd+1),'0.3','0.3','.8',str(len(order)),'10','0'],input=line,capture_output=True,text=True,env={**ENV,'VSA_FX':str(T)}).stdout
        for l in o.splitlines():
            if l[:3]=='PR ': rm=[int(x) for x in l.split('|')[0].split()[1:]]; info=l.split('|',1)[1]
            if l[:3]=='PH ' and len(l.split())>5: ok=True
        if ok: break
    if ok or not rm: continue
    R=set(rm); out=[]
    for z in rm+[T]:
        if z not in par: out.append('%db:start?'%z.bit_length()); continue
        a,b=par[z]; out.append('%s%db = %s%db %s %s%db'%('T' if z==T else 'p',z.bit_length(),'p' if a in R else 'T' if a in t else 'k',a.bit_length(),how(z,a,b),'p' if b in R else 'T' if b in t else 'k',b.bit_length()))
    print(T.bit_length(),'k=%d'%len(rm),'|',' ; '.join(out),'|',info.strip())
