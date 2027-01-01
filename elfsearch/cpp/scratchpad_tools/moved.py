import csv,glob
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
def rd(d):
    f=[g for g in glob.glob(S+d+'/*.csv') if '/._' not in g][0]; return {x['TeamId']:(float(x['Score']),x['TeamName']) for x in csv.DictReader(open(f,encoding='utf-8-sig'))}
def line(t,p): s=sorted(x[0] for x in t.values()); return int(s[int(len(s)*p)-1])
for d in ('lb_d1200','lb_d1220','lb_d1240','lb_d1321','lb_d1401','lb_d1501','lb_d1602','lb_d1702','lb_d1802','lb_drop20','lb_d2023'):
    t=rd(d); print(d,'silver',line(t,.05),'bronze',line(t,.1),'at the public copies (123244-123269)',sum(123244<=x[0]<=123269 for x in t.values()),'below 123136:',sum(x[0]<123136 for x in t.values()))
a,b=rd('lb_d1200'),rd('lb_d2023'); me=123136
mv=[(a[k][0],b[k][0]) for k in b if k in a and b[k][0]<a[k][0]]
print('teams improved since 12:00',len(mv),'| landed on a public copy',sum(123244<=y<=123269 for x,y in mv),'| landed below it, above ours',sum(me<=y<123244 for x,y in mv),'| passed us',sum(x>=me>y for x,y in mv))
p=sorted((x-y,x,y) for x,y in mv if y<123244 and x>=123300); print('jumped from above 123300 to better than any public copy',len(p),[(int(x),int(y)) for d,x,y in p][:14])
