"""ms7read.py : batch ms7: final length against the record (E line: start, end, min of the shrinks) and share of the start's helper values replaced, swap against std, paired by puzzle"""
import re,collections,statistics as st
T=collections.defaultdict(dict)
for l in open('/Volumes/pics/kaggle/santa/work/farm/farm.log',errors='replace'):
    if 'bench=ms7 ' not in l: continue
    m=re.search(r'E (scored_\d+) start (\d+) end (\d+) best (\d+) D (-?\d+) (\d+) of (\d+) L ([\d.]+) \| shr \d+ min (\d+)',l)
    if m: T[m[1]][re.search(r'arm=(\w+)',l)[1]]=(int(m[9])-int(m[2]),int(m[6])/int(m[7]),l.split('@')[-1].strip()[:8])
    else:
        m=re.search(r'run (scored_\d+) (\d+) end ([+-]\d+) .*arm=(\w+)',l)
        if m: T[m[1]].setdefault('r_'+m[4],int(m[3]))
for a in ('std','swap'):
    v=[d[a] for d in T.values() if a in d]
    if v: print('%-4s runs %d | best end against the record: mean %+.2f, list %s | helpers replaced %.0f %%'%(a,len(v),st.mean(x[0] for x in v),sorted(x[0] for x in v),100*st.mean(x[1] for x in v)))
P=[d['swap'][0]-d['std'][0] for d in T.values() if 'std' in d and 'swap' in d]
if len(P)>1: print('pairs %d: swap against std %+.2f +- %.2f steps, better %d worse %d'%(len(P),st.mean(P),st.stdev(P)/len(P)**.5,sum(x<0 for x in P),sum(x>0 for x in P)))
