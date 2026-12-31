import os, ast, shutil
import sys
f = sys.argv[1] if len(sys.argv) > 1 else '/Volumes/pics/kaggle/santa/elfsearch/cpp/farm/farm_master.py'; t = open(f).read()
if len(sys.argv) == 1: shutil.copy(f, '/Volumes/pics/kaggle/santa/elfsearch/cpp/backup/farm_master_before_desc.py')
a = "def result(r,name):\n"; assert t.count(a) == 1
fn = '''def desc_step(k,b,s,v,r,n):
    """31 Dec, test bench: DESCENT of another lineage's LONGER program (queue option desc=N with raw=1 feed=NAME b=ITS LENGTH). The far2 runs gave such starts the
    RECORD length as the engine's 'best', so the engine shrank often only below the record and a step from +3 to +2 was hardly ever caught (4 of 80). Here the run is
    judged against the start's own length. A run that ends shorter writes the new state as feed dz_ID_LEN and queues two runs one level down; a level somebody already
    reached is not started twice. A run without a gain is repeated until N is used up. At record length the state is a far equal-length start of the usual kind: three
    normal runs (bench dz, arm eq) that are fitted and merged like any other. Below the record the normal win path takes over. Every step goes to farm/desc.jsonl."""
    tag=str(r.get('tag','')); p=P[k]; rec=len(rd(LIVE+'best.csv')[k]); kk=k[-4:]; fm=re.search(r'\\bfeed=([\\w-]+)',tag)
    c=[(int(l.split()[2]),l.split()[3:]) for l in v]
    if len(s)>3 and s[2].isdigit() and int(s[2])<b and not r.get('stop') and all(x.isdigit() for x in s[3:]): c.append((int(s[2]),s[3:]))
    lines=[]; mk=lambda bb,nn,f2: '%s 2200 a40=99 a60=99 hi=0.68 lo=0.25 up=.0375 bench=dz arm=d%d desc=%d raw=1 feed=%s b=%d eng=el1'%(kk,bb-rec,nn,f2,bb)
    if c:
        b2,vals=min(c,key=lambda x:x[0]); vv=[int(x) for x in vals if int(x) not in p.start_set]
        open(F+'desc.jsonl','a').write(json.dumps({'id':k,'from':b,'to':b2,'rec':rec,'seed':r.get('seed'),'vals':vv})+'\\n')
        if b2<rec: log('desc',k,'%+d -> %+d: below the record, taken as a win'%(b-rec,b2-rec)); return
        f2='dz_%s_%d'%(kk,b2)
        if os.path.exists(F+'feeds/'+f2+'.txt'): log('desc',k,'%+d -> %+d: level already reached, this branch ends'%(b-rec,b2-rec)); return
        ss=list(p.starts); tt=list(p.targets)
        open(F+'feeds/'+f2+'.txt','w').write("%s %s %d %s %d %s %d %s\\n"%(p.id,p.limit,len(ss),' '.join(map(str,ss)),len(tt),' '.join(map(str,tt)),len(vv),' '.join(map(str,vv))))
        if b2>rec: lines=[mk(b2,3,f2)]*2
        else: lines=['%s 2200 a40=99 a60=99 hi=0.68 lo=0.25 up=.0375 bench=dz arm=eq feed=%s b=%d eng=el1'%(kk,f2,rec)]*3
        log('desc',k,'%+d -> %+d'%(b-rec,b2-rec),'next:',len(lines),'runs')
    elif b<=rec: log('desc',k,'ended: the record is now',rec,'and this start has length',b)
    elif n>1 and fm: lines=[mk(b,n-1,fm.group(1))]
    else: log('desc',k,'gave up at %+d'%(b-rec))
    if lines:
        with L:
            q=open(F+'queue.txt').read() if os.path.exists(F+'queue.txt') else ''; open(F+'queue.tmp','w').write('\\n'.join(lines)+'\\n'+q); os.replace(F+'queue.tmp',F+'queue.txt')
'''
t = t.replace(a, fn + a)
b = "    if r.get('x'): log('x',k,'job',r.get('job')"; assert t.count(b) == 1
t = t.replace(b, "    _dm=re.search(r'\\bdesc=(\\d+)',str(r.get('tag',''))) if RESEARCH else None\n    if _dm:\n        try: desc_step(k,b,s,v,r,int(_dm.group(1)))\n        except Exception as e: log('desc',k,'error',str(e)[:120])\n" + b)
c = "    if 'raw=1' in str(r.get('tag','')): return\n"; assert t.count(c) == 1
t = t.replace(c, "    if 'raw=1' in str(r.get('tag','')):\n        if not _dm: return\n        _rec=len(rd(LIVE+'best.csv')[k]); v=[l for l in v if int(l.split()[2])<_rec]      # a descent run that went below the record is a real win: fit and merge it\n        if not v: return\n")
d = "if 'b' in opt and int(opt['b'])>b: log('stale'"; assert t.count(d) == 1
t = t.replace(d, "if 'b' in opt and int(opt['b'])>b and 'raw' not in opt: log('stale'")
ast.parse(t); open(f + '.new', 'w').write(t); os.replace(f + '.new', f); print('patched')
