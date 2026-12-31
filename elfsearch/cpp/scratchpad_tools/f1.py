"""f1.py [BATCH] : follow-up schedule test on the bench: per arm the runs, the wins (a set shorter than the record the run started from) and the ends above the record"""
import re,sys,collections
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; B=sys.argv[1] if len(sys.argv)>1 else 'f1'
n=collections.Counter(); w=collections.Counter(); st=collections.Counter(); ends=collections.defaultdict(list); secs=collections.Counter(); per=collections.defaultdict(lambda:collections.Counter())
for l in open(S+'farm/farm.log'):
    m=re.match(r'\d\d:\d\d run (scored_\d+) (\d+) end ([+-]\d+) \[([^\]]*)\].* wall (\d+)',l)
    if not m or 'bench=%s '%B not in m.group(4)+' ': continue
    k,b,d,tag,wall=m.groups(); a=re.search(r'arm=(\S+)',tag).group(1); d=int(d); n[a]+=1; w[a]+=d<0; st[a]-=min(d,0); ends[a].append(d); secs[a]+=int(wall); per[k][a]+=1; per[k][a+' win']+=d<0
for a in sorted(n): print('%-5s runs %3d  wins %2d (%.0f%%)  steps %2d  per 100 CPU h %.0f  | ends: %s'%(a,n[a],w[a],100*w[a]/n[a],st[a],st[a]/(secs[a]/360000),' '.join('%+d'%x for x in sorted(ends[a]))))
print('by puzzle:',' '.join('%s[%s]'%(k[-4:],','.join('%s %d/%d'%(a,per[k][a+' win'],per[k][a]) for a in sorted(n))) for k in sorted(per)))
