"""ms7read.py : batches ms7 (std = from scratch at 2.6, swap) and ms8 (h09, h16 = start at .9, 1.6): best length of the second half of the run against the record ('run' line; the E line's min also counts the start itself, so it is not used) and share of the start's helper values replaced (E line), swap against std, paired by puzzle"""
import re,collections,statistics as st
T=collections.defaultdict(dict); D=collections.defaultdict(list)
for l in open('/Volumes/pics/kaggle/santa/work/farm/farm.log',errors='replace'):
    if 'bench=ms7 ' not in l and 'bench=ms8 ' not in l: continue
    a=re.search(r'arm=(\w+)',l)[1]; m=re.search(r' run (scored_\d+) (\d+) end ([+-]\d+) ',l); e=re.search(r'E scored_\d+ start .* D (-?\d+) (\d+) of (\d+)',l)
    if m: T[m[1]][a]=int(m[3])
    if e: D[a].append(int(e[2])/int(e[3]))
for a in ('h09','h11','h16','std','swap'):
    v=[d[a] for d in T.values() if a in d]
    if v: print('%-4s runs %d | best end against the record: mean %+.2f, list %s%s'%(a,len(v),st.mean(v),sorted(v),' | helpers replaced %.0f %%'%(100*st.mean(D[a])) if D[a] else ''))
P=[d['swap']-d['std'] for d in T.values() if 'std' in d and 'swap' in d]
if len(P)>1: print('pairs %d: swap against std %+.2f +- %.2f steps, better %d worse %d'%(len(P),st.mean(P),st.stdev(P)/len(P)**.5,sum(x<0 for x in P),sum(x>0 for x in P)))
for a in ('h09','h16'):
    Q=[d[a]-d['std'] for d in T.values() if 'std' in d and a in d]
    if len(Q)>1: print('pairs %d: %s against from scratch %+.2f +- %.2f steps'%(len(Q),a,st.mean(Q),st.stdev(Q)/len(Q)**.5))
if not T: print('ms7: no runs finished yet')
