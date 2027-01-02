"""refull.py : batch ms6, 2 Jan 08:05: drop the arms h5 and w60 still queued, add per start one full run (2200 s, .68 -> .25, the schedule before 2 Jan) and one more c25 run"""
import os,re
S='/Volumes/pics/kaggle/santa/work/'; q=S+'farm/queue.txt'; L=[l for l in open(q).read().split('\n') if l.strip()]; ms=[l for l in L if 'bench=ms6 ' in l]; rest=[l for l in L if 'bench=ms6 ' not in l]
byst={}; order=[]
for l in open(S+'farm/farm.log',errors='replace'):      # starts already begun come first
    m=re.search(r'bench=ms6 .*?feed=(old_(\d+)_(\d+))',l)
    if m and m[1] not in byst: byst[m[1]]=[]; order.append(m[1])
for l in ms:
    f=re.search(r'feed=(\S+)',l)[1]
    if f not in byst: byst[f]=[]; order.append(f)
    if re.search(r'arm=(c25|h10) ',l): byst[f].append(l)
new=[]
for f in order:
    k,b=f.split('_')[1:]; base='%s %d a40=99 a60=99 bench=ms6 arm=%s feed=%s b=%s raw=1 hi=0.68 lo=0.25 up=0.0375 eng=el3%s'
    new+=[base%(k,2200,'full',f,b,'')]+byst[f]+[base%(k,880,'c25',f,b,' env=VSA_STRETCH:2.5')]
open(q+'.tmp','w').write('\n'.join(new+rest)+'\n'); os.replace(q+'.tmp',q); print('starts',len(order),'test lines',len(ms),'->',len(new),'CPU h %.0f'%(sum(int(l.split()[1]) for l in new)/3600))
