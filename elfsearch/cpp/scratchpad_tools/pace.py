import csv,glob,os,time
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
def rd(d):
    f=[g for g in glob.glob(d+'/*.csv') if '/._' not in g][0]; return {x['TeamId']:(float(x['Score']),x['LastSubmissionDate']) for x in csv.DictReader(open(f,encoding='utf-8-sig'))}
D=sorted(((os.path.getmtime(d),d) for d in glob.glob(S+'lb_*') if os.path.isdir(d) and glob.glob(d+'/*.csv')))
now=time.time(); N=rd(S+'lb_now21'); ME=123135
def nearest(t): return min(D,key=lambda x:abs(x[0]-t))
base=time.mktime((2027,1,1,0,0,0,0,0,-1))
prev=None
for h in [-60,-48,-36,-24,-18,-12,-6,0,3,6,9,12,13,14,15,16,17,18,20.4,(now-base)/3600]:
    m,d=nearest(base+h*3600)
    if abs(m-base-h*3600)>5400 or d==prev: continue
    prev=d; t=rd(d); s=sorted(v[0] for v in t.values()); n=len(s); k=int(n*.05); k10=int(n*.1)
    print(time.strftime('%d %H:%M',time.localtime(m)),'teams',n,'silver',int(s[k-1]),'bronze',int(s[k10-1]),'below 123135:',sum(x<ME for x in s),'| below 123100:',sum(x<123100 for x in s))
s=sorted(v[0] for v in N.values()); n=len(s); k=int(n*.05)
print('we leave silver when',k-sum(x<ME for x in s),'more teams pass; teams at 123136-123180:',sum(ME<x<=123180 for x in s),' 123181-123243:',sum(123180<x<123244 for x in s),' public copies:',sum(123244<=x<=123269 for x in s))
# who passed us today: where from
for a in ('lb_d1200','lb_d1602','lb_d1802'):
    A=rd(S+a); P=[(A[i][0] if i in A else 0,N[i][0]) for i in N if N[i][0]<ME and (i not in A or A[i][0]>=ME)]
    print('since',a[4:],'passed 123135:',len(P),'came from >=123300:',sum(x>=123300 for x,_ in P),'from 123180-123299:',sum(123180<=x<123300 for x,_ in P),'from closer:',sum(ME<=x<123180 for x,_ in P),'median landing',sorted(y for _,y in P)[len(P)//2])
# teams not yet merged that would pass if they keep 59 % of their lead over the public file: those with score s: lead over their old public base 123518
U=[x for x in s if 123270<=x<123518]; lead=[123518-x for x in U]
for f in (.4,.59,.8): print('still unmerged between 123270 and 123517:',len(U),'| would pass us keeping',f,':',sum(123245-f*l<ME for l in lead))
rec=[v for v in N.values() if 123270<=v[0]<123518]
print('their last submission on 31 Dec or later:',sum(d>='2026-12-31' for _,d in rec),'28 Dec or later',sum(d>='2026-12-28' for _,d in rec))
