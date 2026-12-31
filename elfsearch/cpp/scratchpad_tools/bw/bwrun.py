"""bwrun.py SECS STEPS ID.. [seed=N] [bt=N] [out=FILE] : base walk from the live record of each puzzle (bw/vbw*). Prints steps kept, the share of the record's helper
values still present along the walk, and any shorter set (V lines go to FILE, default bw/bw_wins.txt). States are saved to bw/states_ID_SEED.json."""
import sys,subprocess,os,time,json
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P,feed
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
def walk(k,line,secs,steps,seed=1,bt=None,out=None,tag=''):
    p=P[k]; t=line.split(); ns=int(t[2]); nt=int(t[3+ns]); nv=int(t[4+ns+nt]); vals=[int(x) for x in t[5+ns+nt:5+ns+nt+nv]]; tg=set(p.targets); helpers=set(vals)-tg-set(p.start_set)
    n=nv+ns+60; w=3 if n<=192 else 4 if n<=256 else 5
    ENV={**os.environ,'VSA_NM':'1200','VSA_UP':'0','VSA_RL':'0','VSA_MS':'100','VSA_H':'100','VSA_DP':'100','VSA_FR':'1','VSA_DW':'100','VSA_DQ':'100','VSA_K1':'100','VSA_POLISH':'1','VSA_POLISH4':'100000','VSA_EQ':'1','VSA_BW':str(steps),'VSA_PT':str(secs),'VSA_EV':'3'}
    if bt: ENV['VSA_BT']=str(bt)
    t0=time.time(); o=subprocess.run(['nice','-n','10',S+'bw/vbw%d'%w,'1',str(seed),'0.3','0.3','.8',str(nv),'10','0'],input=line,capture_output=True,text=True,env=ENV).stdout.splitlines()
    st=[]; wins=[]
    for l in o:
        a=l.split()
        if a[:1]==['BS']: st.append([int(x) for x in a[3:]])
        if a[:1]==['V'] and int(a[2])<nv: wins.append(l)
        if a[:1]==['P4']: print('   ',l)
    sh=[len(helpers&set(s))/max(1,len(helpers)) for s in st]; ph=[l for l in o if l[:2]=='PH']
    if wins: open(out or S+'bw/bw_wins.txt','a').write('\n'.join(wins)+'\n')
    json.dump({'id':k,'start':vals,'states':st},open(S+'bw/states_%s_%d%s.json'%(k[-4:],seed,tag),'w'))
    print('%s size %d helpers %d | steps kept %d in %.0f s | record helpers still present after 5/10/20/40/last steps: %s | shorter sets %d | %s'%(k[-4:],nv,len(helpers),len(st),time.time()-t0,' '.join('%.0f%%'%(100*sh[i]) for i in (4,9,19,39,len(sh)-1) if 0<=i<len(sh)),len(wins),(ph[0].split('eliminations:')[1][:150] if ph else '')),flush=True)
    return st,wins
if __name__=='__main__':
    X=dict(a.split('=') for a in sys.argv[3:] if '=' in a); B=rd(S+'live/best.csv')
    for a in sys.argv[3:]:
        if '=' in a: continue
        k='scored_'+a[-4:]; walk(k,feed(P[k],B[k])+'\n',int(sys.argv[1]),int(sys.argv[2]),int(X.get('seed',1)),X.get('bt'),X.get('out'))
