"""lbpass.py DIR_OLD DIR_NEW : teams that were behind us in the old snapshot and are ahead of (or level with) us in the new one; and the size of every team's step in the zone around us."""
import csv,glob,sys,collections
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
def rd(d): return {x['TeamId']:x for x in csv.DictReader(open(glob.glob(S+d+'/*.csv')[0],encoding='utf-8-sig'))}
A=rd(sys.argv[1]); B=rd(sys.argv[2])
me=[t for t in B if 'moranzavdi' in B[t]['TeamMemberUserNames']][0]; a0=float(A[me]['Score']); b0=float(B[me]['Score'])
print('us: %d -> %d'%(a0,b0))
P=[(float(B[t]['Score']),float(A[t]['Score']) if t in A else 0,B[t]['LastSubmissionDate'][5:16],int(B[t]['SubmissionCount'])-(int(A[t]['SubmissionCount']) if t in A else 0),int(B[t]['SubmissionCount'])) for t in B if t!=me and float(B[t]['Score'])<=b0 and (t not in A or float(A[t]['Score'])>a0)]
P.sort(); print('teams that passed us:',len(P))
for s,a,d,dn,n in P: print('  now %d  was %s  gain %s  last submission %s UTC  submissions in between %d (total %d)'%(s,'%d'%a if a else 'not on board',int(a-s) if a else '-',d,dn,n))
G=[int(float(A[t]['Score'])-float(B[t]['Score'])) for t in B if t in A and 123200<=float(B[t]['Score'])<=123600]
c=collections.Counter('0' if g==0 else '1-3' if g<=3 else '4-10' if g<=10 else '11-20' if g<=20 else '21-50' if g<=50 else '51+' for g in G)
print('teams now between 123200 and 123600:',len(G),'| gain since the old snapshot:',' '.join('%s: %d'%(k,c[k]) for k in ('0','1-3','4-10','11-20','21-50','51+')))
