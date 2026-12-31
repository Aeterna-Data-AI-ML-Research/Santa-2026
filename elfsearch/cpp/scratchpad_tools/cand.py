import json,re,glob,collections
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
b=json.load(open(S+'live/bound.json')); g={x[0]:x[1]-x[2] for x in json.load(open(S+'live/gaps.json'))}
tried=set()
for f in glob.glob(S+'r*logs/s*.txt')+glob.glob(S+'live/logs/s[1-4].txt')+['slowmac.log']:
    t=open(f).read(); tried|=set(re.findall(r'(?:run|WIN|trace) (scored_\d+)',t))
tried|={'scored_'+x for x in '0993 0580 0826 0204 0170 0106 0090 0016'.split()}
mix=[k for k,v in b.items() if v[4]>3]
h=collections.Counter((int(b[k][3]//3*3),int(b[k][1]//20*20)) for k in mix)
print('mixed class by (bits, length):'); [print('  bits %d-%d len %d-%d: %d'%(a,a+2,l,l+19,n)) for (a,l),n in sorted(h.items()) if n>=8]
c=sorted([k for k in mix if 40<=b[k][3]<47 and 150<=b[k][1]<=190 and k not in tried],key=lambda k:(-(k in g),abs(b[k][3]-43.5)))
print(len(c),'untried, 40-47 bits, 150-190 steps'); print(' '.join(k[-4:]+('*' if k in g else '') for k in c))
json.dump(c,open(S+'cand11.json','w'))
