"""rate6.py : batch ms6, shortenings per CPU hour by arm, only starts where both 'full' and 'c25' have runs; per run: probability; also the chance that a run of each arm shortens, paired by start (c25 share of runs against full)"""
import re,collections,math
S='/Volumes/pics/kaggle/santa/work/'; T=collections.defaultdict(lambda:collections.defaultdict(list))
for l in open(S+'farm/farm.log',errors='replace'):
    m=re.search(r'run scored_\d+ (\d+) end ([+-]\d+) \[(.*?)\]',l)
    if m and 'bench=ms6 ' in m[3]: T[re.search(r'feed=(\S+)',m[3]+' ')[1]][re.search(r'arm=(\w+)',m[3])[1]].append(int(m[2]))
SEC={'full':2200,'c25':880,'h5':440,'h10':220,'w60':880}
for nm,X in (('all starts',T),('starts with full and c25',{f:d for f,d in T.items() if d['full'] and d['c25']})):
    print(nm,len(X))
    for a in SEC:
        v=[x for d in X.values() for x in d.get(a,[])]
        if v: w=sum(x<0 for x in v); h=len(v)*SEC[a]/3600; print('  %-5s runs %3d shortened %3d = %3.0f %% | %.1f CPU h | %.2f +- %.2f per CPU h'%(a,len(v),w,100*w/len(v),h,w/h,math.sqrt(max(w,1))/h))
