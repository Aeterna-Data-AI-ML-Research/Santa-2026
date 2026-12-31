"""early.py : could a standard reheat be stopped early? Mean length above the start at each trace point, winners against the rest (farm.log)."""
import sys,re,collections
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
W=[];O=[]
for l in open(S+'farm/farm.log'):
    if ' run scored_' not in l or 'lns' in l or 'big=' in l or 'st1' in l or 'st2' in l or ('feed=' in l and 'rec_' not in l): continue
    a=l.split(); n0=int(a[3])
    try: e=int(a[5])
    except Exception: continue
    pr=[x.split(':') for x in a if re.fullmatch(r'\d\.\d+:\d+\.\d',x)]
    if len(pr)!=5 or not .6<float(pr[0][0])<.7: continue
    v=[float(m)-n0 for s,m in pr]; (W if e<0 else O).append(v)
print('standard reheats with a full trace: winners',len(W),'others',len(O))
for i in range(5):
    w=sorted(x[i] for x in W); o=sorted(x[i] for x in O)
    print('trace point %d: winners mean %+.2f (max %+.1f, 90%% below %+.1f) | others mean %+.2f, median %+.1f'%(i+1,sum(w)/len(w),w[-1],w[int(.9*len(w))],sum(o)/len(o),o[len(o)//2]))
for i in (1,2,3):
    for th in (2.0,3.0,4.0,5.0,6.0):
        kw=sum(1 for x in W if x[i]<=th); so=sum(1 for x in O if x[i]>th); print('stop after point %d if mean above start > %.0f: keeps %d of %d winners, stops %d of %d others (saves %.0f%% of CPU)'%(i+1,th,kw,len(W),so,len(O),100*so*(4-i)/5/(len(O)+len(W))))
