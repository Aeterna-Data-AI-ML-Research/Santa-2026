"""basemob.py SECS ID.. : how much of a record's shared base moves in a production reheat (hi .68 -> lo .25)?
Record values are classed by the number of targets they serve (1 = private, 2-4, 5-15, 16+ = base). For each run prints, per class,
the share of the record's values still present in the run's best shrunk end set (S line), and the size of the end set."""
import sys,os,subprocess,collections,json
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
from lns import derive
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
B=rd(S+'live/best.csv'); secs=sys.argv[1]; SEEDS=[int(x) for x in os.environ.get('SEEDS','11,12').split(',')]; HI=os.environ.get('HI','0.68')
ENV={**os.environ,'VSA_NM':'600','VSA_STAGE':'1','VSA_UP':'.0375','VSA_PW':'2','VSA_RL':'0','VSA_TR':'1'}
def cls(n): return 0 if n<=1 else 1 if n<=4 else 2 if n<=15 else 3
NAME=['private (1 target)','serves 2-4','serves 5-15','base (16+)']; tot=collections.Counter()
for a in sys.argv[2:]:
    k='scored_'+a; p=P[k]; order,par=derive(p,B[k]); need=collections.defaultdict(set); T=set(p.targets)
    for z in reversed(order):
        if z in T: need[z].add(z)
        for u in par[z]:
            if u in par: need[u]|=need[z]
    c={z:cls(len(need[z])) for z in order}; nt=[z for z in order if z not in T]
    n=len(order)+len(p.starts)+60; w=3 if n<=192 else 4 if n<=256 else 5 if n<=320 else 6 if n<=384 else 7
    line=open(S+'farm/feeds/rec_%s.txt'%a).read()
    print(a,'record',len(order),'| targets',len(T),'| non-target values by class:',[sum(1 for z in nt if c[z]==i) for i in range(4)],flush=True)
    for sd in SEEDS:
        o=subprocess.run([S+'sub/vel%d'%w,secs,str(sd),HI,'0.25','.8',str(len(order)),'10','0'],input=line,capture_output=True,text=True,env=ENV).stdout.splitlines()
        s=[l.split() for l in o if l[:2]=='S ']; v=[l.split() for l in o if l[:2]=='V ']
        if not s: print('   seed',sd,'no end set'); continue
        E=set(map(int,s[-1][3:])); row=[]
        for i in range(4):
            m=[z for z in nt if c[z]==i]; kept=sum(1 for z in m if z in E); row.append('%d of %d'%(kept,len(m))); tot[i,'n']+=len(m); tot[i,'k']+=kept
        new=[z for z in E if z not in par and z not in p.start_set]
        print('   seed %d: end set %d (record %d)%s | kept: %s | new values %d'%(sd,int(s[-1][2]),len(order),', SHORTER found' if v else '',', '.join(row),len(new)),flush=True)
        open(S+'sub/basemob.jsonl','a').write(json.dumps({'id':a,'secs':secs,'hi':HI,'seed':sd,'end':int(s[-1][2]),'kept':row,'new':len(new)})+'\n')
print('all runs, share of the record\'s values kept:',', '.join('%s %.0f%%'%(NAME[i],100*tot[i,'k']/max(1,tot[i,'n'])) for i in range(4)))
