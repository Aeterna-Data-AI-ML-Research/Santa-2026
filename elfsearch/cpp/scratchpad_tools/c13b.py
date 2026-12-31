import json,collections
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
b=json.load(open(S+'live/bound.json')); c=json.load(open(S+'cand13.json'))
for k in c['left11']: print(k[-4:],'%.1f'%b[k][3],b[k][1],'sd %.1f'%b[k][4],'gap',b[k][0])
st=set(c['started'])
h=collections.Counter(); u=collections.Counter()
for k,v in b.items():
    if v[4]>3 and v[1]>=155:
        key=(int(v[3]//2*2)); h[key]+=1
        if k not in st: u[key]+=1
print('mixed >=155 steps by bits: total',dict(sorted(h.items())),'not started',dict(sorted(u.items())))
print('mixed 44-50 bits not started:',' '.join('%s:%.0f/%d'%(k[-4:],v[3],v[1]) for k,v in sorted(b.items(),key=lambda x:x[1][3]) if v[4]>3 and 44.5<=v[3]<50 and k not in st))
