"""kbharvest.py [--go] : end states of base-kick runs that came back to RECORD LENGTH (bench: farm/ends0.jsonl with bench=kb; local: bw/kick_states.jsonl) become
equal-length starts of our own making: feed kbe_ID_N and two standard runs each (bench kbe; arm far = under 60 % of the record's helper values kept, mid = 60-80 %).
The question they answer: does a far state made by our own engine win like another lineage's equal-length program (24 % of runs) or like a near relative (no more
than the record itself)? Already harvested states are remembered in kbe_done.json. Lines go to the queue front."""
import sys,json,os,glob
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P,replay
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; B=rd(S+'live/best.csv'); dp=S+'kbe_done.json'; done=set(json.load(open(dp))) if os.path.exists(dp) else set()
E=[]
for l in open(S+'farm/ends0.jsonl'):
    try: e=json.loads(l)
    except Exception: continue
    if 'bench=kb ' in str(e.get('tag'))+' ': E.append((e['id'],e['b'],e['vals'],'bench'))
if os.path.exists(S+'bw/kick_states.jsonl'):
    for l in open(S+'bw/kick_states.jsonl'):
        e=json.loads(l)
        if e['end']==e['b']: E.append((e['id'],e['b'],e['vals'],'local'))
lines=[]; n=0; rows=[]
for k,b,vals,src in E:
    p=P[k]; st=set(p.start_set); tg=set(p.targets); v=[x for x in vals if x not in st]; key='%s_%d'%(k,hash(frozenset(v))%10**9)
    if key in done or len(B[k])!=b or len(v)!=b: continue
    rec=set(replay(p,B[k]))-st-tg; sh=len(rec&set(v))/max(1,len(rec)); done.add(key)
    if sh>=.8: rows.append((k[-4:],b,sh,'near, not used')); continue
    n+=1; i=len(glob.glob(S+'farm/feeds/kbe_%s_*.txt'%k[-4:]))+1; nm='kbe_%s_%d'%(k[-4:],i); arm='far' if sh<.6 else 'mid'; rows.append((k[-4:],b,sh,arm+' '+src))
    if '--go' in sys.argv:
        ss=list(p.starts); tt=list(p.targets); open(S+'farm/feeds/'+nm+'.txt','w').write("%s %s %d %s %d %s %d %s\n"%(p.id,p.limit,len(ss),' '.join(map(str,ss)),len(tt),' '.join(map(str,tt)),len(v),' '.join(map(str,v))))
    lines+=['%s 2200 a40=99 a60=99 hi=0.68 lo=0.25 up=.0375 bench=kbe arm=%s feed=%s b=%d eng=el1'%(k[-4:],arm,nm,b)]*2
for r in rows: print('  %s length %d helpers kept %.0f%% -> %s'%(r[0],r[1],100*r[2],r[3]))
print('record-length kick states: new %d | lines %d'%(n,len(lines)))
if '--go' in sys.argv and lines:
    p=S+'farm/queue.txt'; q=open(p).read(); open(p+'.tmp','w').write('\n'.join(lines)+'\n'+q); os.replace(p+'.tmp',p)
if '--go' in sys.argv: json.dump(sorted(done),open(dp,'w'))
