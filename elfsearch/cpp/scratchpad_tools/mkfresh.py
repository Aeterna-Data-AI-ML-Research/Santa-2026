"""mkfresh.py [--go] : bench batch 'fresh' on the records that the PGKM16 merge of 30 Dec made shorter (scratchpad gh_pgkm/merged.json): first runs at a new record length,
from another engine's programs. Records of 120+ steps: one run of 6600 s (arm F3) and three of 2200 s (arm F1), equal CPU per arm = the run-length test on fresh records.
Records under 120 steps: two standard runs (arm Fs). Longest records first. Lines go behind what is left of batch len and in front of len2.
Also writes round_pool.txt (the 120+ records, longest first) for the Kaggle rounds (mkround.py reads it)."""
import sys,os,json
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; B=rd(S+'live/best.csv'); m=json.load(open(S+'gh_pgkm/merged.json'))
ids=sorted(m,key=lambda k:-len(B[k])); big=[k for k in ids if len(B[k])>=120]; small=[k for k in ids if len(B[k])<120]
print('fresh records:',len(ids),'| 120+ steps:',len(big),'| under 120:',len(small))
opt='a40=99 a60=99 hi=0.68 lo=0.25 up=.0375 bench=fresh arm=%s eng=el1 rec=1'; new=[]
for k in big: new.append('%s 6600 '%k[-4:]+opt%'F3'); new+=['%s 2200 '%k[-4:]+opt%'F1']*3
for k in small: new+=['%s 2200 '%k[-4:]+opt%'Fs']*2
print('lines',len(new),'CPU hours %.0f'%(sum(int(l.split()[1]) for l in new)/3600))
if '--go' not in sys.argv: sys.exit()
open(S+'round_pool.txt','w').write('\n'.join(big)+'\n')
p=S+'farm/queue.txt'; q=[l for l in open(p).read().split('\n') if l.strip()]
i=max([j for j,l in enumerate(q) if 'bench=len ' in l or 'bench=pf1' in l or 'bench=f1' in l]+[-1])+1
out=q[:i]+new+q[i:]; open(p+'.tmp','w').write('\n'.join(out)+'\n'); os.replace(p+'.tmp',p)
print('queue: %d lines before, %d now; fresh lines placed at line %d; round_pool.txt %d records'%(len(q),len(out),i,len(big)))
