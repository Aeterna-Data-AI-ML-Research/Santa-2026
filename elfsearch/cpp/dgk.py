"""dgk.py SECS ids : engine diagnostics from the best program, cold run: rebuild calls, plans found and time by private chain length k"""
import sys,json,random,subprocess,os
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; B=rd(S+'best.csv'); BIN=os.environ.get('BIN','vsa')
def go(k):
    k='scored_'+k; p=P[k]; vs=[x for x in dict.fromkeys(replay(p,B[k])) if x not in p.start_set]; s=starts_of(p); t=list(p.targets); w=min(6,max(2,(len(vs)+len(s)+60+63)//64))
    inp=' '.join(map(str,[k,p.limit,len(s),*s,len(t),*t,len(vs),*vs,0]))+'\n'
    o=subprocess.run(['nice','-n','15',f'./{BIN}{w}',sys.argv[1],str(random.randrange(10**6)),'.3','.08','.8',str(len(vs)),'10','0'],input=inp,capture_output=True,text=True,env={**os.environ,'VSA_NM':'600','VSA_DG':'1','VSA_UP':'0'}).stdout
    return k+f' len {len(vs)} bits {p.limit.bit_length()}\n'+'\n'.join(l[:420] for l in o.split('\n') if l[:2] in ('DG','E ','DX'))
with ThreadPoolExecutor(3) as ex:
    for r in ex.map(go,sys.argv[2:]): print(r,flush=True)
