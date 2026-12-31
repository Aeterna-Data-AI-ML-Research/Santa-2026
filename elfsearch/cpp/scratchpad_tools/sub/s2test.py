"""s2test.py SECS REG BIN [N] : run a register fitter on the first N lines of cases59.txt (shorter 59-bit sets that never fit); a P line is checked with the referee."""
import sys,subprocess,time
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import P,is_valid
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
secs,reg,binp=sys.argv[1],sys.argv[2],sys.argv[3]; N=int(sys.argv[4]) if len(sys.argv)>4 else 999; src=sys.argv[5] if len(sys.argv)>5 else S+'sub/cases59.txt'
L=[l for l in open(src)][:N]; t=time.time(); fit=0; pk=[]
for l in L:
    o=subprocess.run([binp,secs,'1',reg],input=l,capture_output=True,text=True).stdout.strip(); a=o.split()
    if a and a[0]=='P':
        x=o.split('|')[1].split(); sc=''
        try: ins=[[x[i],*map(int,x[i+1:i+4])] for i in range(0,len(x),4)]; good=bool(is_valid(P[a[1]],ins))
        except Exception as e: ins=[]; good=False; sc=str(e)[:60]
        fit+=good; pk.append(int(a[3])); print(a[1],'FITS' if good else 'REFEREE FAILS','len',len(ins),'peak',a[3],'secs',a[4],'' if good else sc,flush=True)
    else: pk.append(int(a[3]) if len(a)>3 else 99); print(' '.join(a[:5]),flush=True)
print('%d cases, %d fit, peaks: %s, wall %.0f s'%(len(L),fit,' '.join(map(str,sorted(pk))),time.time()-t))
