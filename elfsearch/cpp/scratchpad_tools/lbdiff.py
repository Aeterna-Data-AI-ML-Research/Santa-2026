"""lbdiff.py DIR_OLD DIR_NEW LO HI : teams whose score changed between two leaderboard snapshots and now sit in [LO,HI]; score clusters in the new one."""
import csv,glob,sys,collections
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
def rd(d): return {x['TeamId']:x for x in csv.DictReader(open(glob.glob(S+d+'/*.csv')[0],encoding='utf-8-sig'))}
A=rd(sys.argv[1]); B=rd(sys.argv[2]); lo,hi=float(sys.argv[3]),float(sys.argv[4])
mv=[(float(B[t]['Score']),float(A[t]['Score']) if t in A else None,B[t]['LastSubmissionDate'][5:16],int(B[t]['SubmissionCount'])) for t in B if lo<=float(B[t]['Score'])<=hi and (t not in A or A[t]['Score']!=B[t]['Score'])]
mv.sort(); print('teams that moved into or within the band:',len(mv),'| new on the board:',sum(a is None for _,a,_,_ in mv))
frm=collections.Counter('new' if a is None else 'from above the silver line zone (>%d)'%hi if a>hi else 'within the band' for _,a,_,_ in mv); print(dict(frm))
for s,a,d,n in mv[:60]: print('  now %d  was %s  last submission %s UTC  submissions %d'%(s,'-' if a is None else '%d'%a,d,n))
c=collections.Counter(int(float(B[t]['Score'])) for t in B if lo<=float(B[t]['Score'])<=hi)
print('clusters now (score: teams):',' '.join('%d:%d'%x for x in sorted(c.items()) if x[1]>=3))
c0=collections.Counter(int(float(A[t]['Score'])) for t in A if lo<=float(A[t]['Score'])<=hi)
print('clusters before:',' '.join('%d:%d'%x for x in sorted(c0.items()) if x[1]>=3))
