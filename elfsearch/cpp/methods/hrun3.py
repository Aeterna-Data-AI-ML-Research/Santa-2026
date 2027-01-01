"""hrun.py OUT SECS SEEDS IDS ARMS [HI] [JOBS] : paired local runs. ARMS = name:engine:VAR=v,VAR=v;... ; one json line per run; engine end sets refereed by derivability"""
import sys,subprocess,os,time,json
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P,feed_x,replay
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; H=S+'hl/'
out,secs,seeds,ids,arms=sys.argv[1:6]; hi=sys.argv[6] if len(sys.argv)>6 else '5'; J=int(sys.argv[7]) if len(sys.argv)>7 else 5
B=rd(S+'live/best.csv'); NEU=json.load(open(H+(os.environ['NEUTRAL'] if 'json' in os.environ['NEUTRAL'] else 'neutral.json'))) if os.environ.get('NEUTRAL') else {}; up='.6' if float(hi)>=3 else '.0375'
def der(p,vals):
    have=set(p.starts); left=set(vals)-have
    while left:
        new={w for w in left if any((w-a) in have or (a-w) in have or (w+a) in have or (w%a==0 and w//a in have) or (w*a in have) or (a%w==0 and a//w in have) for a in have if a>0) or w==1}
        if not new: return False
        have|=new; left-=new
    return set(p.targets)<=have and all(0<w<=p.limit for w in vals)
def run(a):
    k,sd,arm=a; n,eng,ev=(arm.split(':')+[''])[:3]; p=P['scored_'+k]; r=B['scored_'+k]; b=len(r); v=[y for y in dict.fromkeys(replay(p,r)) if y not in p.start_set]
    v=NEU.get(k,v)
    w=max(3,-(-(len(v)+len(p.starts)+60)//64)); w=min(4,w)
    env={**os.environ,'VSA_NM':'600','VSA_STAGE':'1','VSA_UP':up,'VSA_PW':'2','VSA_RL':'0','VSA_TR':'1'}; env.update(x.split('=') for x in ev.split(',') if x)
    q=subprocess.run(['nice','-n','12',H+f'{eng}_{w}',secs,str(sd),env.get('HI',hi),env.get('LO','.25'),'.8',str(b),'10','0'],input=feed_x(p,v,[]),capture_output=True,text=True,env=env)
    o=q.stdout.split('\n'); E=[l for l in o if l[:2]=='E ']; d={'id':k,'seed':sd,'arm':n,'rec':b,'rc':q.returncode,'err':q.stderr[-100:],'la':[l for l in o if l[:3]=='LA '],'tr':[l[3:] for l in o if l[:3]=='TR '][::3]}
    ss=[l for l in o if l[:2]=='S ']
    if ss: x=list(map(int,ss[-1].split()[2:])); d['end']=x[0]-b; d['ok']=der(p,x[1:]); d['vals']=x[1:]
    vl=[l for l in o if l[:2]=='V ']; 
    if vl and hi!='5': d['minV']=min(int(l.split()[2]) for l in vl)-b
    d['E']=E[-1][:260] if E else ''
    open(H+out,'a').write(json.dumps(d)+'\n'); return d
T=[(k,int(s),a) for s in seeds.split(',') for k in ids.split(',') for a in arms.split(';')]
t=time.time()
with ThreadPoolExecutor(J) as ex: R=list(ex.map(run,T))
import statistics as st
print('wall %.0f s'%(time.time()-t)); names=[a.split(':')[0] for a in arms.split(';')]; base={(d['id'],d['seed']):d for d in R if d['arm']==names[0]}
for n in names:
    D=[d for d in R if d['arm']==n]; e=[d['end'] for d in D if 'end' in d]; df=[d['end']-base[d['id'],d['seed']]['end'] for d in D if 'end' in d and 'end' in base[d['id'],d['seed']]]
    print('%-10s runs %d ends %d bad %d mean %+.2f  diff to %s %+.2f +- %.2f | %s'%(n,len(D),len(e),sum(d.get('ok') is False for d in D),st.mean(e) if e else 99,names[0],st.mean(df) if df else 0,st.stdev(df)/len(df)**.5 if len(df)>1 else 0,' '.join('%+d'%x for x in sorted(e))))
    for d in D:
        if d['rc'] or d['err']: print('   rc',d['rc'],d['id'],d['err'])
