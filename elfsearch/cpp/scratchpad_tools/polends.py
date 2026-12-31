"""polends.py MODE : polish the END STATES of bench runs that finished at their start length (farm/ends0.jsonl) and the chained-walk / descent states in farm/feeds.
Question: does a run leave exits unused that an exhaustive check of every one-step rebuild would catch? MODE s strict, d deep (60 s limit)."""
import sys,subprocess,os,time,json,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; mode=sys.argv[1]; B=rd(S+'live/best.csv')
ENV={**os.environ,'VSA_NM':'1200','VSA_UP':'0','VSA_RL':'0','VSA_MS':'100','VSA_H':'100','VSA_DP':'100','VSA_FR':'1','VSA_DW':'100','VSA_DQ':'100','VSA_POLISH':'2'}
if mode=='d': ENV.update({'VSA_K1':'100','VSA_POLISH2':'40','VSA_POLISH3':'1','VSA_POLISH4':'1','VSA_EQ':'1','VSA_PT':'60'})
E=[json.loads(l) for l in open(S+'farm/ends0.jsonl')]; seen=set(); c=collections.Counter(); t0=time.time(); out=open(S+'polends_%s.V'%mode,'a')
for e in E:
    k=e['id']; p=P[k]; v=[x for x in e['vals'] if x not in set(p.starts)]; key=(k,frozenset(v))
    if key in seen: continue
    seen.add(key); t=sorted(set(p.targets)); n=len(v)+len(p.starts)+60; w=3 if n<=192 else 4 if n<=256 else 5 if n<=320 else 6 if n<=384 else 7
    line=' '.join(map(str,[k,p.limit,len(p.starts),*p.starts,len(t),*t,len(v),*v]))+'\n'
    o=subprocess.run(['nice','-n','10',S+'sub/veq%d'%w,'1','1','0.3','0.3','.8',str(len(v)),'10','0'],input=line,capture_output=True,text=True,env=ENV).stdout.splitlines()
    best=min([len(v)]+[int(l.split()[2]) for l in o if l[:2]=='V ']); c['states']+=1; c['shorter']+=best<len(v); c['bad']+=any(l[:3]=='BAD' for l in o)
    if best<len(v):
        print(k,'state',len(v),'->',best,'| live record',len(B[k]),'| run:',e['tag'][:70],flush=True)
        for l in o:
            if l[:2]=='V ' and int(l.split()[2])==best: out.write(l+'\n'); break
print('mode',mode,dict(c),'%.0f s'%(time.time()-t0))
