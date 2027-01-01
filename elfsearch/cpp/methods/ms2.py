"""ms2.py N : (1) drop the me1 test lines; (2) the N best-rated record-start lines (rec=1, 2200 s, el1) become pairs: the same puzzle with el1 (arm=old) and with me2 base swaps (arm=swap), bench=mr, adjacent in the queue"""
import os,sys,re,json
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; p=S+'farm/queue.txt'; q=[l for l in open(p).read().split('\n') if l.strip()]; n0=len(q)
q=[l for l in q if 'bench=ms ' not in l+' ']; PR=json.load(open(S+'prio.json')); N=int(sys.argv[1])
ok=lambda l:'rec=1' in l and l.split()[1]=='2200' and re.search(r'bench=(p1|p2|fresh|n2|len2)\b',l) and 'hi=0.68' in l
c=sorted({l.split()[0][-4:] for l in q if ok(l)},key=lambda k:-PR.get('scored_'+k,.02))[:N]; used={k:2 for k in c}; rest=[]
for l in q:      # two queued runs of the puzzle are replaced by the pair, so the total work stays the same
    k=l.split()[0][-4:]
    if ok(l) and used.get(k,0)>0: used[k]-=1; continue
    rest.append(l)
new=[]
for k in c:
    for a,e in (('old','eng=el1'),('swap','eng=me2 env=VSA_PM:25+VSA_ME:4')): new.append('%s 2200 a40=99 a60=99 hi=0.68 lo=0.25 up=.0375 bench=mr arm=%s %s rec=1'%(k,a,e))
out=new+rest; open(p+'.tmp','w').write('\n'.join(out)+'\n'); os.replace(p+'.tmp',p); print('lines',n0,'->',len(out),'pairs',len(c),'replaced',sum(2-v for v in used.values())); print([(k,PR.get('scored_'+k)) for k in c[:8]],[(k,PR.get('scored_'+k)) for k in c[-3:]])
