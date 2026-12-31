"""poltry.py MODE [N] : polish of the descent start files (other-lineage programs 1-4 steps above our record).
MODE s = strict (every private chain rebuilt with fewer new values); d = deep (also equal-length rebuilds, swaps and equal-cost elimination of shared values, 60 s limit)"""
import sys,subprocess,os,time,glob,collections
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; mode=sys.argv[1]; N=int(sys.argv[2]) if len(sys.argv)>2 else 10**6
ENV={**os.environ,'VSA_NM':'1200','VSA_UP':'0','VSA_RL':'0','VSA_MS':'100','VSA_H':'100','VSA_DP':'100','VSA_FR':'1','VSA_DW':'100','VSA_DQ':'100','VSA_POLISH':'2'}
if mode=='d': ENV.update({'VSA_K1':'100','VSA_POLISH2':'40','VSA_POLISH3':'1','VSA_POLISH4':'1','VSA_EQ':'1','VSA_PT':'60'})
c=collections.Counter(); t00=time.time()
for f in sorted(glob.glob(S+'farm/feeds/dz_*.txt'))[:N]:
    line=open(f).read(); t=line.split(); ns=int(t[2]); nt=int(t[3+ns]); nv=int(t[4+ns+nt]); n=nv+ns+60; w=3 if n<=192 else 4 if n<=256 else 5 if n<=320 else 6 if n<=384 else 7
    t0=time.time(); o=subprocess.run(['nice','-n','10',S+'sub/veq%d'%w,'1','1','0.3','0.3','.8',str(nv),'10','0'],input=line,capture_output=True,text=True,env=ENV)
    L=o.stdout.splitlines(); best=min([nv]+[int(l.split()[2]) for l in L if l[:2]=='V ']); c['n']+=1; c['shorter']+=best<nv
    if best<nv or mode=='d' and c['n']<=3: print(os.path.basename(f),nv,'->',best,'%.1f s'%(time.time()-t0),[l[:150] for l in L if l[:1] in 'PE'][:4],flush=True)
print('mode',mode,dict(c),'%.0f s'%(time.time()-t00))
