"""patch_weak.py [FILE] : job server guard against WEAK runs (31 Dec). A worker that runs far below its own usual speed (the second Mac did 5.8 million
events per 2200 s run instead of 48 million from 10:45 on) returns nearly empty runs that spoil bench readings and use up the tries of a descent.
- result(): events per CPU second of each 2200 s bench run against the 75th percentile of that worker's last 200 normal runs; under a quarter = WEAK. A weak run
  without a gain is logged with 'WEAK', its line goes back to the queue (front; a probe line back to the end) and nothing else is done with it.
- job(): a worker flagged weak in the last 90 minutes gets one probe job at a time, taken from the END of the queue; a normal run clears the flag."""
import os, ast, shutil, sys
f = sys.argv[1] if len(sys.argv) > 1 else '/Volumes/pics/kaggle/santa/elfsearch/cpp/farm/farm_master.py'; t = open(f).read()
if len(sys.argv) == 1: shutil.copy(f, '/Volumes/pics/kaggle/santa/elfsearch/cpp/backup/farm_master_before_weak.py')
# 1 next_id: tail mode
a = "def next_id(cur=True):\n"; assert t.count(a) == 1; t = t.replace(a, "def next_id(cur=True,tail=False):\n")
a = "    if qi is None and RESEARCH: return None\n"; assert t.count(a) == 1
t = t.replace(a, "    if tail and qi is not None: qi=max([i for i,x in enumerate(q) if (cur or not any(y.startswith('eng=') for y in x)) and not any(y.startswith(('desc=','chain=','wk=')) for y in x)] or [qi])      # 31 Dec: a probe job for a machine that runs far below its usual speed is the LAST plain line; the front is kept for full-strength runs\n" + a)
# 2 job(): one probe at a time for a weak worker
a = "        s2=take_stage2() if not (RESEARCH or (END and END-time.time()<1500)) else None\n"; assert t.count(a) == 1
t = t.replace(a, "        _slow=bool(RESEARCH and time.time()-W[name].get('weakt',0)<5400)\n        if _slow and sum(1 for d in JOBS.values() if d.get('name')==name and time.time()-d.get('t0',0)<7200)>=1: return {'wait':300}      # 31 Dec: weak machine = one probe job at a time\n" + a)
a = "            x0=next_id(wver==VER)\n"; assert t.count(a) == 1; t = t.replace(a, "            x0=next_id(wver==VER,_slow)\n")
a = "; save()\n"; i = t.index("        W[name]['jobs']+=1; JOBS[N[0]]={'id':k,'name':name,'t0':time.time(),'best':b,'secs':secs,"); j = t.index(a, i); assert t[i:j].count('\n') == 0
t = t[:j] + "; JOBS[N[0]]['tail']=_slow" + t[j:]
# 3 result(): detect, log, put the line back
a = "    log('run',k,b,(r.get('stop') or 'end %+d'%(m-b))+(' ['+r['tag']+']' if r.get('tag') else ''),'seed',r.get('seed'),'wall',r.get('wall'),str(r.get('tr',''))[:90],'@'+name)\n"; assert t.count(a) == 1
pre = '''    weak=False; _sec=float((jb or {}).get('secs') or 0); _t=str(r.get('tag',''))
    try:
        _e=next((str(l) for l in r.get('x',[]) if str(l)[:2]=='E ' and ' ev ' in str(l)),None)
        if RESEARCH and _e and _sec>=600 and 'bench=' in _t and not r.get('stop') and name in W:
            with L:
                _rt=int(re.search(r' ev (\\d+)',_e).group(1))/_sec; _h=W[name].setdefault('evr',[]); _ref=sorted(_h)[int(len(_h)*.75)] if len(_h)>=12 else 0
                weak=_ref>0 and _rt<.25*_ref
                if weak: W[name]['weakt']=time.time()
                else: _h.append(round(_rt)); del _h[:-200]; W[name].pop('weakt',None)
    except Exception as e: log('weak',k,'check failed',str(e)[:80])
'''
b = a.replace("(r.get('stop') or 'end %+d'%(m-b))+", "(r.get('stop') or 'end %+d'%(m-b))+(' WEAK' if weak else '')+")
post = '''    if weak and m>=b:      # 31 Dec: a nearly empty run tells nothing: the line goes back (front; a probe line to the end), no chain or descent step, no end state kept
        _n=int((re.search(r'\\bwk=(\\d+)',_t) or [0,0])[1]); _tl=bool((jb or {}).get('tail')); _ln='%s %d %s'%(k[-4:],int(_sec),re.sub(r'\\s*\\bwk=\\d+','',_t).strip())
        if _tl or _n<2:
            with L:
                q=open(F+'queue.txt').read() if os.path.exists(F+'queue.txt') else ''; open(F+'queue.tmp','w').write((q+('' if q.endswith('\\n') or not q else '\\n')+_ln+'\\n') if _tl else (_ln+' wk=%d\\n'%(_n+1)+q)); os.replace(F+'queue.tmp',F+'queue.txt')
        log('weak',k,'run at under a quarter of the usual speed of','@'+name,'| line put back at the',('end' if _tl else 'front') if (_tl or _n<2) else 'nowhere (third time)')
        if r.get('x'): log('x',k,'job',r.get('job'),('['+_t+']') if _t else '',' | '.join(str(l)[:170] for l in r['x'][:3]),'@'+name)
        return
'''
t = t.replace(a, pre + b + post)
ast.parse(t); open(f + '.new', 'w').write(t); os.replace(f + '.new', f); print('patched')
