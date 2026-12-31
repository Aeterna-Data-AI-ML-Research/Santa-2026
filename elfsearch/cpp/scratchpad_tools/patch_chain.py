import os,ast
f='/Volumes/pics/kaggle/santa/elfsearch/cpp/farm/farm_master.py'; t=open(f).read()
a="def result(r,name):\n"; assert t.count(a)==1
fn='''def chain_step(k,b,s,r,n):
    """31 Dec, test bench: CHAINED WALKS (queue option chain=N). Another lineage's equal-length program that shares under 60 % of the values with our record wins 24 % of
    reheats; near relatives (60 %+ shared) win none. A 300 s walk comes back to record length in about 4 of 10 tries and keeps about 88 % of the values, so N walks in a
    row, each from the last equal-length end state, should reach a FAR state of our own. A walk that does not come back is tried again (try= counts all walks, limit 60).
    At 5 links left and at the end the state is saved and standard reheats from it are queued (bench cw, arms far5 / far10). Every link is logged to farm/chain.jsonl."""
    tag=str(r.get('tag','')); tm=re.search(r'\\btry=(\\d+)',tag); tries=int(tm.group(1)) if tm else 0; p=P[k]; fn='cw_%s_%d'%(k[-4:],b)
    if b!=len(rd(LIVE+'best.csv')[k]): log('chain',k,'ended: the record changed'); return
    lines=[]
    if len(s)>3 and s[2].isdigit() and int(s[2])==b and not r.get('stop') and all(x.isdigit() for x in s[3:]):
        v=[int(x) for x in s[3:] if int(x) not in p.start_set]; ss=list(p.starts); tt=list(p.targets); n-=1
        txt="%s %s %d %s %d %s %d %s\\n"%(p.id,p.limit,len(ss),' '.join(map(str,ss)),len(tt),' '.join(map(str,tt)),len(v),' '.join(map(str,v)))
        open(F+'feeds/'+fn+'.txt','w').write(txt); open(F+'chain.jsonl','a').write(json.dumps({'id':k,'b':b,'left':n,'try':tries,'vals':v})+'\\n')
        if n in (5,0):
            arm='far5' if n else 'far10'; open(F+'feeds/'+fn+'_'+arm+'.txt','w').write(txt)
            lines+=['%s 2200 a40=99 a60=99 hi=0.68 lo=0.25 up=.0375 bench=cw arm=%s feed=%s_%s b=%d eng=el1'%(k[-4:],arm,fn,arm,b)]*(2 if n else 3)
    if n>0 and tries<60: lines=['%s 300 a40=99 a60=99 hi=0.68 lo=0.25 up=.0375 bench=cw arm=walk chain=%d try=%d eng=el1 %s'%(k[-4:],n,tries+1,('feed=%s b=%d'%(fn,b)) if os.path.exists(F+'feeds/'+fn+'.txt') else 'rec=1')]+lines
    elif n>0: log('chain',k,'gave up after',tries,'walks with',n,'links left')
    if lines:
        with L:
            q=open(F+'queue.txt').read() if os.path.exists(F+'queue.txt') else ''; open(F+'queue.tmp','w').write('\\n'.join(lines)+'\\n'+q); os.replace(F+'queue.tmp',F+'queue.txt')
'''
t=t.replace(a,fn+a)
b="    if r.get('x'): log('x',k,'job',r.get('job')"; assert t.count(b)==1
t=t.replace(b,"    _cm=re.search(r'\\bchain=(\\d+)',str(r.get('tag',''))) if RESEARCH else None\n    if _cm:\n        try: chain_step(k,b,s,r,int(_cm.group(1)))\n        except Exception as e: log('chain',k,'error',str(e)[:120])\n"+b)
ast.parse(t); open(f+'.new','w').write(t); os.replace(f+'.new',f); print('patched')
