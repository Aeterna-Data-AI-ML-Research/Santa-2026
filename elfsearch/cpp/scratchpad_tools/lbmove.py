"""lbmove.py [HOURS] : leaderboard snapshots of the last HOURS: teams, our rank and score, silver / bronze lines, and how many teams sit in bands just under the silver line."""
import csv,glob,re,sys,calendar,time
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; H=float(sys.argv[1]) if len(sys.argv)>1 else 14
P=[]
for f in glob.glob(S+'lb_*/*.csv'):
    m=re.search(r'(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)',f)
    if not m: continue
    t=calendar.timegm(time.strptime(m[1],'%Y-%m-%dT%H:%M:%S'))
    if t<time.time()-3600*H: continue
    try: R=list(csv.DictReader(open(f,encoding='utf-8-sig')))
    except Exception: continue
    P.append((t,R))
P.sort(key=lambda x:x[0]); last=None
for t,R in P:
    sc=[float(x['Score']) for x in R]; n=len(sc); sr=int(n*.05); me=[(int(x['Rank']),float(x['Score'])) for x in R if 'moranzavdi' in x['TeamMemberUserNames']]
    row=(n,sr,int(sc[sr-1]),int(sc[int(n*.10)-1]),me[0] if me else None)
    if row!=last: print(time.strftime('%d %H:%M',time.localtime(t)),'teams',n,'silver rank',sr,'line',row[2],'bronze',row[3],'| us rank %d score %d'%(me[0][0],me[0][1]) if me else '','| cushion',int(row[2]-me[0][1]) if me else '','steps',sr-me[0][0] if me else '','places | teams at or under: 123400:',sum(s<=123400 for s in sc),'123450:',sum(s<=123450 for s in sc),'123500:',sum(s<=123500 for s in sc))
    last=row
