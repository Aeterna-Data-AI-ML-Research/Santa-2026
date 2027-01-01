"""pre2.py LOG CTL : like pre.py, class from resid.json; also steps gained against the start program (olds.json)"""
import json,sys,statistics as st
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; R=json.load(open(S+'resid.json')); O=json.load(open(S+'hl/olds.json'))
D=[json.loads(l) for l in open(sys.argv[1])]; c=sys.argv[2]
for d in D: d['g']=d.get('minV',d['end'])-(len(O[d['id']])-d['rec']) if d['id'] in O else d['end']; d['eq']=bool(R['scored_'+d['id']][1])
b={(d['id'],d['seed']):d for d in D if d['arm']==c}
for a in sorted({d['arm'] for d in D},key=lambda a:a!=c):
    for n,f in (('all',lambda d:1),('eq39',lambda d:d['eq']),('mix',lambda d:not d['eq'])):
        x=[(d['end']-b[d['id'],d['seed']]['end'],min(0,d['g'])-min(0,b[d['id'],d['seed']]['g'])) for d in D if d['arm']==a and (d['id'],d['seed']) in b and f(d)]; w=[d['g'] for d in D if d['arm']==a and f(d)]
        if len(x)>1: print('%-5s %-5s pairs %3d  end diff %+.2f +- %.2f | runs that shortened the start %d, steps %d, step diff %+.2f +- %.2f'%(a,n,len(x),st.mean(y[0] for y in x),st.stdev(y[0] for y in x)/len(x)**.5,sum(y<0 for y in w),-sum(min(0,y) for y in w),st.mean(y[1] for y in x),st.stdev(y[1] for y in x)/len(x)**.5))
