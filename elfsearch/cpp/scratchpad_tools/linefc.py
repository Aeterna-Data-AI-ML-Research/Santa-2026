"""linefc.py OLDDIR NEWDIR OLDPUB NEWPUB : after a public release, where do the medal lines settle? Teams that already merged (dropped to NEWPUB or below since OLDDIR) show how
much of their own lead over the old public file survives the merge; the same share is applied to the teams that have not merged yet."""
import csv,glob,sys,statistics as st
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
def rd(d):
    r=list(csv.DictReader(open(glob.glob(S+d+'/*.csv')[0]))); return {x['TeamId']:float(x['Score']) for x in r}
A=rd(sys.argv[1]); N=rd(sys.argv[2]); OP,NP=float(sys.argv[3]),float(sys.argv[4]); ME=float(open(S+'live/last_total').read())
line=lambda v,p: sorted(v)[int(len(v)*p)-1]
j=[(OP-A[k],NP-N[k]) for k in N if k in A and A[k]>NP+5 and N[k]<=NP]
print('teams that merged since:',len(j),'| exactly at the public file:',sum(b==0 for a,b in j))
for lo,hi in ((-999999,0),(1,10),(11,40),(41,100),(101,249)):
    g=[(a,b) for a,b in j if lo<=a<=hi]
    if g: print('  own lead before %6s..%d: %d teams, lead before (median) %.0f -> after %.0f'%(lo if lo>-9999 else 'none',hi,len(g),st.median(a for a,b in g),st.median(b for a,b in g)))
g=[(a,b) for a,b in j if a>=11]; al=sum(b for a,b in g)/max(1,sum(a for a,b in g)); print('share of the own lead that survives (teams with 11+): %.2f from %d teams'%(al,len(g)))
print('now      : 2%% %d  3%% %d  4%% %d  silver %d  bronze %d'%tuple(line(N.values(),p) for p in (.02,.03,.04,.05,.1)))
for name,share,frac in (('all teams within 300 merge, share as measured',al,300),('same, full lead kept',1.0,300)):
    v=[(min(s,NP-max(0,OP-s)*share) if s<=OP+frac else s) for s in N.values()]
    print('%-48s: 2%% %d  3%% %d  4%% %d  silver %d  bronze %d | our %d would be rank %d of %d'%((name,)+tuple(line(v,p) for p in (.02,.03,.04,.05,.1))+(ME,1+sum(s<ME for s in v),len(v))))
print('now below our last submission:',sum(s<ME for s in N.values()),'| at 10:20:',sum(s<ME for s in A.values()))
