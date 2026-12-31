import json,re,glob
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad'
g=json.load(open(S+'/live/gaps.json')); b=json.load(open(S+'/live/bound.json'))
t={}
for f in glob.glob(S+'/r8logs/s*.txt')+glob.glob(S+'/live/logs/s[1-4].txt')+['slowmac.log']:
    for l in open(f):
        m=re.match(r'(?:\d\d:\d\d )?run (scored_\d+) ',l)
        if m and not re.search(r'end \+[4-9]\d\d',l): t[m[1]]=t.get(m[1],0)+1
it=g.items() if isinstance(g,dict) else [(x[0],x[1:]) for x in g]
for k,v in sorted(it,key=lambda z:b[z[0]][1] if z[0] in b else 0):
    x=b.get(k); print(k,'gap',v,'len',x[1],'bits %.0f sd %.1f targets %d'%(x[3],x[4],x[5]),'slow runs',t.get(k,0))
