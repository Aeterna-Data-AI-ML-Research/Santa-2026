# growth engine check: run one puzzle, referee every set it prints
import sys,subprocess,os,time
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P,feed_x,replay,to_prog
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; k='scored_'+sys.argv[1]; secs=sys.argv[2]; seed=sys.argv[3]; hi=sys.argv[4] if len(sys.argv)>4 else '5'
B=rd(S+'live/best.csv'); p=P[k]; b=len(B[k]); v=[y for y in dict.fromkeys(replay(p,B[k])) if y not in p.start_set]
env={**os.environ,'VSA_NM':'600','VSA_STAGE':'1','VSA_UP':'.6','VSA_PW':'2','VSA_RL':'0','VSA_TR':'1'}
t=time.time(); q=subprocess.run(['nice','-n','15',S+'gr1_test',secs,seed,hi,'.25','.8',str(b),'10','0'],input=feed_x(p,v,[]),capture_output=True,text=True,env=env)
o=q.stdout.split('\n'); print(sys.argv[1],'record',b,'rc',q.returncode,'wall %.0f'%(time.time()-t),'err',q.stderr[-200:])
for l in o:
    if l[:2] in ('LA','E ') or l[:3]=='BAD': print(' ',l[:420])
print('  TR lines',sum(l[:3]=='TR ' for l in o),'V lines',sum(l[:2]=='V ' for l in o))
s=[l for l in o if l[:2]=='S ']
if s:
    x=list(map(int,s[-1].split()[2:])); n,vals=x[0],x[1:]
    have=set(p.starts); left=set(vals)-have; lim=p.limit
    while left:
        new={w for w in left if any((w-a) in have or (a-w) in have or (w+a) in have or (w%a==0 and w//a in have) or (w*a in have) or (a%w==0 and a//w in have) for a in have if a>0)}
        if not new: break
        have|=new; left-=new
    try: pr=to_prog(p,vals); m=len(pr) if pr else None
    except Exception as e: m='err '+str(e)[:60]
    print('  final set',n,'distinct',len(set(vals)),'over limit',sum(w>lim for w in vals),'not derivable',len(left),'targets missing',len(set(p.targets)-have),'program',m)
