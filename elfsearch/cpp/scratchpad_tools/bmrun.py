"""bmrun.py SECS ID.. [tb=0.6] [bd=2] [bx=4] [bt=40] [seeds=1] [par=3] [ed=2] : base Metropolis walk (bw/vbm*) from the live record of each puzzle.
Prints kept / refused moves, best size against the start, and how far the record-length states along the walk are from the record. Shorter sets go to bw/kick_wins.txt
(bw/takewin.py fits and merges them); states at record length to bw/bm_states.jsonl."""
import sys,subprocess,os,time,json
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P,feed
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
X=dict(a.split('=') for a in sys.argv[2:] if '=' in a); secs=int(sys.argv[1]); ids=['scored_'+a[-4:] for a in sys.argv[2:] if '=' not in a]; B=rd(os.environ.get('BEST',S+'live/best.csv'))
def one(j):
    k,seed=j; p=P[k]; line=feed(p,B[k])+'\n'; t=line.split(); ns=int(t[2]); nt=int(t[3+ns]); nv=int(t[4+ns+nt]); vals=[int(x) for x in t[5+ns+nt:5+ns+nt+nv]]; helpers=set(vals)-set(p.targets)-set(p.start_set)
    n=nv+ns+60; w=3 if n<=192 else 4 if n<=256 else 5
    ENV={**os.environ,'VSA_NM':'1200','VSA_UP':'0','VSA_RL':'0','VSA_MS':'100','VSA_H':'100','VSA_DP':'100','VSA_FR':'1','VSA_DW':'100','VSA_DQ':'100','VSA_K1':'100','VSA_POLISH':'1','VSA_POLISH4':'100000','VSA_EQ':'1',
         'VSA_BM':X.get('tb','0.6'),'VSA_BD':X.get('bd','2'),'VSA_BX':X.get('bx','4'),'VSA_BT':X.get('bt','40'),'VSA_ED':X.get('ed','2'),'VSA_PT':str(secs),**({'VSA_BL':X['bl']} if 'bl' in X else {}),'VSA_BC':X.get('bc','1'),'VSA_EV':X.get('ev','1')}
    t0=time.time(); o=subprocess.run(['nice','-n','10',S+'bw/vbm%d'%w,'1',str(seed),'0.3','0.3','.8',str(nv),'10','0'],input=line,capture_output=True,text=True,env=ENV).stdout.splitlines()
    st=[[int(x) for x in l.split()[3:]] for l in o if l[:3]=='BS ']; wins=[l for l in o if l[:2]=='V ' and int(l.split()[2])<nv]; bm=[l for l in o if l[:3]=='BM ']
    if wins: open(S+'bw/kick_wins.txt','a').write('\n'.join(wins)+'\n')
    sh=[len(helpers&set(s))/max(1,len(helpers)) for s in st]
    with open(S+'bw/bm_states.jsonl','a') as h:
        for s in st[-3:]: h.write(json.dumps({'id':k,'arm':'bm','seed':seed,'secs':secs,'b':nv,'end':len(s),'vals':s})+'\n')
    best=min([nv]+[int(l.split()[2]) for l in wins])
    return '%s seed %d size %d | best %+d | %s | record-length states seen %d, helpers kept first/last %s | %.0f s'%(k[-4:],seed,nv,best-nv,(bm[0].split('base walk:')[1].strip()[:150] if bm else 'no summary: '+' / '.join(o[-2:])[:120]),len(st),(('%.0f%% / %.0f%%'%(100*sh[0],100*sh[-1])) if sh else '-'),time.time()-t0)
jobs=[(k,s) for k in ids for s in range(1,int(X.get('seeds',1))+1)]
with ThreadPoolExecutor(int(X.get('par',3))) as ex:
    for r in ex.map(one,jobs): print(r,flush=True)
