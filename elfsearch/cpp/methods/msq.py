"""msq.py BENCH ENG SECS SEEDS IDSFILE START.json PER "arm[:VAR:v+VAR:v]" ... : research lines for the home machines: unrelated starts, paired arms, result logged only; dealt PER in front of each existing line (time share about a quarter)"""
import sys,os,json
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P,feed_x
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; B=rd(S+'live/best.csv')
bench,eng,secs,seeds,idf,start,per=sys.argv[1:8]; arms=sys.argv[8:]; V=json.load(open(S+'hl/'+start)); ids=idf.split(',') if ',' in idf else open(S+'hl/'+idf).read().strip().split(','); pre='neu' if 'neutral' in start else start.split('.')[0]
hot='hi=0.68 lo=0.25 up=.0375' if start.startswith('olds') else 'hi=5 lo=.25 up=.6'
for k in ids:
    f=S+'farm/feeds/%s_%s.txt'%(pre,k); K='scored_'+k
    if not os.path.exists(f): open(f,'w').write(feed_x(P[K],V[k],[]))
new=[]
for s in range(int(seeds)):
    for k in ids:
        for a in arms:
            n,_,e=a.partition(':'); new.append('%s %s a40=99 a60=99 bench=%s arm=%s eng=%s feed=%s_%s b=%d raw=1 %s%s'%(k,secs,bench,n,eng,pre,k,len(B['scored_'+k]),hot,' env='+e if e else ''))
p=S+'farm/queue.txt'; q=[l for l in open(p).read().split('\n') if l.strip()]; out=[]; i=0; per=int(per)
while new:
    out+=new[:per]; new=new[per:]
    if i<len(q): out.append(q[i]); i+=1
out+=q[i:]; open(p+'.tmp','w').write('\n'.join(out)+'\n'); os.replace(p+'.tmp',p); print('queue',len(q),'->',len(out)); print('\n'.join(out[:5]))
