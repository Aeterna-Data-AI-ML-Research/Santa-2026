#!/bin/bash
# livelog.sh : read the live logs of the search notebooks, save them, and merge any gain printed there (every program is refereed first)
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; K=$(ls -d ~/Library/Python/*/bin | head -1)/kaggle; mkdir -p $S/live/logs
for q in 1 2 3 4 5; do r=santa-2026-engine-search-$q; [ $q = 4 ] && r=santa-2026-own-value-set-annealer; (perl -e 'alarm 25; exec @ARGV' $K kernels logs -f moranzavdi/$r > $S/live/logs/s$q.txt 2>/dev/null) & done 2>/dev/null; wait 2>/dev/null
cd /Volumes/pics/kaggle/santa/elfsearch/cpp; cat $S/live/logs/s?.txt | sed -n 's/.*PROGRAM \({.*}\).*/\1/p' > live_wins.jsonl; for q in 1 2 3 4 5; do echo "s$q: $(grep -c '^run\| run ' $S/live/logs/s$q.txt) runs, $(grep -c 'WIN' $S/live/logs/s$q.txt) gains | $(grep -v outdated $S/live/logs/s$q.txt | tail -1 | cut -c1-120)"; done
cat $S/live/logs/s?.txt | sed -n 's/.*UNFIT \({.*}\).*/\1/p' | sort -u > live_unfit.jsonl; [ -s live_unfit.jsonl ] && echo "shorter but not yet fitting: $(wc -l < live_unfit.jsonl)"
cat $S/live/logs/s?.txt | sed -n 's/.*END_SET \({.*}\).*/\1/p' | sort -u >> $S/live/ends_kaggle.jsonl; sort -u -o $S/live/ends_kaggle.jsonl $S/live/ends_kaggle.jsonl
[ -s live_wins.jsonl ] && python3 merge_wins.py live_wins.jsonl; true
