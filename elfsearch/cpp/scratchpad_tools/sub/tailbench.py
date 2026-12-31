"""tailbench.py : overnight yardstick on this Mac, ONE search at a time. Sub-problem = the private part of the last 18 targets of a strong public record
(lns.make tail:18), every other value free. The strong record's own part is the reference (end +0). Settings are run one after another on the same sub-problem."""
import sys,json,subprocess,os,time
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
import lns
from run_vsa import P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
BASE={'VSA_NM':'600','VSA_STAGE':'1','VSA_UP':'.6','VSA_PW':'2','VSA_RL':'0','VSA_TR':'1'}
SET=[('base 600 s',600,{}),('lookahead 600 s',600,{'VSA_LA':'1'}),('4x candidates 600 s',600,{'VSA_NM':'2400'}),('base 2400 s',2400,{})]
for seed in (1,2):
    for a in ('0670','0571','0335'):
        k='scored_'+a; line,m=lns.make(k,18,'tail',seed); n=m['cone']+m['keep']+len(P[k].starts)+60; w=4 if n<=256 else 5
        for name,secs,env in SET:
            t0=time.time(); o=subprocess.run(['nice','-n','10',S+'sub/eng%d'%w,str(secs),str(seed*100+7),'5.0','0.25','.8',str(m['cone']),'10','0'],input=line+'\n',capture_output=True,text=True,env={**os.environ,**BASE,**env}).stdout.splitlines()
            sz=[int(l.split()[2]) for l in o if l[:2] in ('V ','S ')]; la=[l for l in o if l[:3]=='LA ']
            r={'id':a,'seed':seed,'setting':name,'cone':m['cone'],'end':(min(sz)-m['cone']) if sz else None,'wall':round(time.time()-t0),'la':la[0][:120] if la else ''}
            open(S+'sub/tailbench.jsonl','a').write(json.dumps(r)+'\n'); print(time.strftime('%H:%M'),r,flush=True)
