#!/bin/bash
# lb.sh TAG : download the leaderboard into a fresh folder and print the top-5% line and where a score would rank
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; K=$(ls -d ~/Library/Python/*/bin | head -1)/kaggle; d=$S/lb_$1; rm -rf $d; mkdir -p $d; $K competitions leaderboard santa-2026 --download -p $d >/dev/null 2>&1; cd $d && unzip -oq *.zip && python3 -I -c "
import csv,glob,sys,collections
r=list(csv.DictReader(open(glob.glob('*.csv')[0]))); n=len(r); k=int(n*.05); sc=[float(x['Score']) for x in r]; c=collections.Counter(sc); me=float(sys.argv[1])
print('teams',n,'top-5% rank',k,'line',int(sc[k-1]),'| our',int(me),'rank',sum(1 for s in sc if s<me)+1,'| biggest group',max(c.items(),key=lambda x:x[1]),'| teams between',sum(1 for s in sc if sc[k-1]<s<me))" $(cat $S/live/last_total)
