"""evrate.py : search steps per second (ev / wall) on Kaggle against the home machines, by program length band."""
import re,glob,collections
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
F=collections.defaultdict(list)
for l in open(S+'farm/farm.log',errors='replace'):
    m=re.search(r'run (scored_\d+) (\d+) end.*bench=(\w+).*wall (\d+).*@(\S+)',l)
    if m: last=(m.group(1),int(m.group(2)),int(m.group(4)),m.group(5).split('-')[0]+'-'+m.group(5).split('-')[1][:6]); continue
    m=re.search(r' x (scored_\d+) job .* ev (\d+) ',l)
    if m and 'last' in dir() and last and last[0]==m.group(1) and 'rec=1' in l and 'hi=0.68' in l:
        F[(last[3],last[1]//40*40)].append(int(m.group(2))/last[2]); last=None
for k in sorted(F): print('%-12s length %3d-%3d: %4d runs, median %6.0f steps per second'%(k[0],k[1],k[1]+39,len(F[k]),sorted(F[k])[len(F[k])//2]))
K=collections.defaultdict(list); n=0
for f in sorted(glob.glob(S+'r3[01]logs/s*.txt'))+sorted(glob.glob(S+'live/logs/s[1567].txt')):
    t=open(f,errors='replace').read()
    for m in re.finditer(r'E (scored_\d+) start (\d+) end (\d+) best (\d+) \| shr \d+ min \d+ ev (\d+)',t): K[int(m.group(2))//40*40].append(int(m.group(5))); n+=1
print('Kaggle E lines',n)
for k in sorted(K): print('Kaggle       length %3d-%3d: %4d runs, median ev %d'%(k,k+39,len(K[k]),sorted(K[k])[len(K[k])//2]))
