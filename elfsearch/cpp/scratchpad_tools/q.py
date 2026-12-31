import json,sys
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
B=json.load(open(S+'live/bound.json')); K=set(x for l in json.load(open(S+'plan_r8.json'))['order'] for x in l)
K={x if x.startswith('scored') else 'scored_'+x for x in K}
r=[(b[0],b[1],k) for k,b in B.items() if b[4]<1.5 and b[3]<42 and k not in K]
r.sort(reverse=True); print(len(r),r,file=sys.stderr); print(','.join(k[7:] for g,n,k in r))
