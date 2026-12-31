import sys,subprocess,os
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
from lns import derive
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
B=rd(sys.argv[1]); k='scored_'+sys.argv[2]; p=P[k]; order,par=derive(p,B[k]); t=sorted(set(p.targets))
line=' '.join(map(str,[k,p.limit,len(p.starts),*p.starts,len(t),*t,len(order),*order]))+'\n'
ENV={**os.environ,'VSA_NM':'600','VSA_UP':'0','VSA_K1':'100','VSA_RL':'0','VSA_MS':'100','VSA_H':'100'}
for T in t[-int(sys.argv[3]):]:
    o=subprocess.run([S+'sub/vprobe4','1','1','0.3','0.3','.8',str(len(order)),'10','0'],input=line,capture_output=True,text=True,env={**ENV,'VSA_FX':str(T)})
    print(T.bit_length(),'|',' / '.join(l for l in o.stdout.splitlines() if l[:2] in('PH','PA','BA'))[:200],o.stderr[:80])
