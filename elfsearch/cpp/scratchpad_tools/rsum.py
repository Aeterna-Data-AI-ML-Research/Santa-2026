"""rsum.py LOGDIR : one line per notebook with each run's outcome (reads Kaggle logs as JSON stream or plain text)"""
import sys,json,re,glob
for f in sorted(glob.glob(sys.argv[1]+'/s?.txt')):
    t=open(f).read()
    try:
        j=json.loads(t); t=''.join(x.get('data','') for x in j)
    except Exception: pass
    o=[]
    for m in re.finditer(r'^(run|WIN) scored_(\d+) (\d+) (.*)$',t,re.M):
        o.append(m[2]+' '+m[3]+(' WIN '+m[4].split()[0] if m[1]=='WIN' else ' '+re.sub(r' wall.*| seed.*','',m[4])))
    print(f[-6:-4]+':','; '.join(o)[:560])
