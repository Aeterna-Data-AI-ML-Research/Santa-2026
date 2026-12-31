"""dpbench.py : paired local test of the exhaustive deep scan (VSA_DP=5) against the same engine without it, ONE search at a time.
Sub-problem = the private part of the last 18 targets of a strong public record (lns.make tail:18), 600 CPU s from scratch. Results: sub/dpbench.jsonl"""
import sys,json,subprocess,os,time
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
import lns
from run_vsa import P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
BASE={'VSA_NM':'600','VSA_STAGE':'1','VSA_UP':'.6','VSA_PW':'2','VSA_RL':'0','VSA_TR':'1'}
ARMS=[('base',{}),('deep5',{'VSA_DP':'5'})]
for seed in range(1,40):
    for a in ('0670','0571','0335','0386','0849'):
        k='scored_'+a; line,m=lns.make(k,18,'tail',seed); n=m['cone']+m['keep']+len(P[k].starts)+60; w=4 if n<=256 else 5
        for name,env in (ARMS if seed%2 else ARMS[::-1]):
            t0=time.time(); o=subprocess.run(['nice','-n','10',S+'sub/vdp%d'%w,'600',str(seed*100+7),'5.0','0.25','.8',str(m['cone']),'10','0'],input=line+'\n',capture_output=True,text=True,env={**os.environ,**BASE,**env}).stdout.splitlines()
            sz=[int(l.split()[2]) for l in o if l[:2] in ('V ','S ')]; dp=[l for l in o if l[:3]=='DP ']
            r={'id':a,'seed':seed,'arm':name,'cone':m['cone'],'end':(min(sz)-m['cone']) if sz else None,'wall':round(time.time()-t0),'dp':dp[0][:110] if dp else ''}
            open(S+'sub/dpbench.jsonl','a').write(json.dumps(r)+'\n'); print(time.strftime('%H:%M'),r,flush=True)
