import json,re,glob
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
b=json.load(open(S+'live/bound.json')); tried=set()
for f in glob.glob(S+'r*logs/s*.txt')+glob.glob(S+'live/logs/s[1-4].txt')+['slowmac.log']:
    tried|=set(re.findall(r'(?:run|WIN|trace) (scored_\d+)',open(f).read()))
tried|=set(json.load(open(S+'cand11.json')))|{'scored_'+x for x in '0993 0580 0826 0204 0170 0106 0090 0016 0037'.split()}
mix=[k for k,v in b.items() if v[4]>3 and k not in tried]
G={'A 39-47 bits, 100-149 steps':[k for k in mix if 39<=b[k][3]<47 and 100<=b[k][1]<150],
   'B 48-53 bits, 170-205 steps':[k for k in mix if 48<=b[k][3]<54 and 170<=b[k][1]<=205],
   'D 33-39 bits, 140-175 steps':[k for k in mix if 33<=b[k][3]<39 and 140<=b[k][1]<=175],
   'E 36-39 bits, 120-139 steps':[k for k in mix if 36<=b[k][3]<39 and 120<=b[k][1]<140]}
for n,l in G.items(): print(n,len(l),' '.join(k[-4:] for k in sorted(l,key=lambda k:-b[k][1])[:14]))
json.dump({n[0]:sorted(l,key=lambda k:-b[k][1]) for n,l in G.items()},open(S+'cand12.json','w'))
