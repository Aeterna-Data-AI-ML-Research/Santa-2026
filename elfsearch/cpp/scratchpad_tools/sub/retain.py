"""retain.py : how many values of the strong start survive in the own-start feeds (ends of base runs)"""
import sys,os
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
import lns
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
for a in ('0335','0386','0571','0670','0849'):
    f=S+'farm/feeds/%s_%s.txt'%(sys.argv[1] if len(sys.argv)>1 else 'own',a)
    if not os.path.exists(f): continue
    line,m=lns.make('scored_'+a,18,'tail',1); t=line.split(); ns=int(t[2]); nt=int(t[3+ns]); cone=set(t[5+ns+nt:]); tg=set(t[4+ns:4+ns+nt])
    u=open(f).read().split(); own=set(u[5+ns+nt:])
    print(a,'cone',len(cone),'own end',len(own),'kept from the start: %d of %d non-target values'%(len((own&cone)-tg),len(cone-tg)))
