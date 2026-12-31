"""curve.py LOGDIRS.. : mean length above the record against temperature s, for runs that won and runs that did not (Kaggle logs, runs=1 rounds)"""
import sys,re,glob,json,collections
W=collections.defaultdict(list); Lo=collections.defaultdict(list); n=[0,0]
for d in sys.argv[1:]:
    for f in glob.glob(d+'/s?.txt'):
        t=open(f).read()
        i=t.find('[{')
        try: t=''.join(x.get('data','') for x in json.loads(t[i:])) if i>=0 else t
        except Exception: pass
        tr=collections.defaultdict(list)
        for m in re.finditer(r'^trace (scored_\d+) (\d+) s ([\d.]+) above record ([+-][\d.]+) at ([\d.]+) h',t,re.M): tr[m[1]].append((float(m[3]),float(m[4]),float(m[5])))
        wins=set(re.findall(r'^WIN (scored_\d+)',t,re.M)); full=set(k for k,v in tr.items() if v and min(x[0] for x in v)<=0.36)
        for k,v in tr.items():
            if k not in full: continue
            n[k in wins]+=1
            for s,a,h in v: (W if k in wins else Lo)[round(s,2)].append(a)
print('complete runs: winners',n[1],'others',n[0])
for s in sorted(set(W)|set(Lo),reverse=True):
    w=W.get(s,[]); l=Lo.get(s,[])
    if len(w)+len(l)>=4: print('s %.2f  winners %s max %s  others %s'%(s,('%+5.1f (n=%d)'%(sum(w)/len(w),len(w))) if w else '   -   ',('%+.1f'%max(w)) if w else '-',('%+5.1f (n=%d)'%(sum(l)/len(l),len(l))) if l else '   -   '))
