"""pre.py LOG.jsonl CTL : interim paired table, overall and by class"""
import json,sys,statistics as st
D=[json.loads(l) for l in open(sys.argv[1])]; c=sys.argv[2]; b={(d['id'],d['seed']):d.get('end') for d in D if d['arm']==c}
EQ='0953 0853 0847 0224 0242 0745 0422 0281 0389 0703 0742 0215'.split()
for a in sorted({d['arm'] for d in D}-{c}):
    for n,f in (('all',lambda k:1),('eq39',lambda k:k in EQ),('mix',lambda k:k not in EQ)):
        x=[d['end']-b[d['id'],d['seed']] for d in D if d['arm']==a and 'end' in d and b.get((d['id'],d['seed'])) is not None and f(d['id'])]
        if len(x)>1: print('%-8s %-5s pairs %3d diff %+.2f +- %.2f better %d worse %d'%(a,n,len(x),st.mean(x),st.stdev(x)/len(x)**.5,sum(y<0 for y in x),sum(y>0 for y in x)))
