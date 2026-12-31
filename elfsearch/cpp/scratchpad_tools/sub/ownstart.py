"""ownstart.py ID SECS SEED : run the base engine on the tail:18 sub-problem of a strong record and write a feed whose start set is the ENGINE's own end set
(the best shrunk set of the second half, S line) instead of the strong record's cone -> farm/feeds/own_ID.txt ; prints the end against the cone."""
import sys,subprocess,os
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
import lns
from run_vsa import P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
a,secs,seed=sys.argv[1],sys.argv[2],int(sys.argv[3]); k='scored_'+a; line,m=lns.make(k,18,'tail',seed); t=line.split(); ns=int(t[2]); nt=int(t[3+ns]); head=t[:4+ns+nt]
n=m['cone']+m['keep']+len(P[k].starts)+60; w=4 if n<=256 else 5
ENV={**os.environ,'VSA_NM':'600','VSA_STAGE':'1','VSA_UP':'.6','VSA_PW':'2','VSA_RL':'0','VSA_TR':'1'}
src=os.environ.get('OWNFROM'); dst=os.environ.get('OWNTO','own')
if src: line=open(S+'farm/feeds/%s_%s.txt'%(src,a)).read().strip()
o=subprocess.run(['nice','-n','10',S+'sub/vgs%d'%w,secs,str(seed*100+7),'5.0','0.25','.8',str(m['cone']),'10','0'],input=line+'\n',capture_output=True,text=True,env=ENV).stdout.splitlines()
best=None
for l in o:
    f=l.split()
    if f and f[0] in ('V','S') and (best is None or int(f[2])<len(best)): best=f[3:]
if not best: print(a,'no set'); sys.exit(1)
assert len(best)==len(set(best))
open(S+'farm/feeds/%s_%s.txt'%(dst,a),'w').write(' '.join(head+[str(len(best))]+best)+'\n')
open(S+'farm/feeds/%s_%s.b'%(dst,a),'w').write('%d %d\n'%(m['cone'],len(best)))
print(a,'cone',m['cone'],'own start',len(best),'= +%d'%(len(best)-m['cone']),'width',w,flush=True)
