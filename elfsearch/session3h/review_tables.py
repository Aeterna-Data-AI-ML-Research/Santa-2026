"""Review summaries generated from job records and wall-clock durations."""
from collections import Counter

def comparison(events,flag,labels):
    lines=['| Mode | Search | Jobs | Scheduled/min | Accepted/min | Recoveries/min | Shorter results |',
           '|---|---|---:|---:|---:|---:|---:|']
    for mode in ['neural','deep']:
        for value,label in enumerate(labels):
            selected=[e for e in events if e['engine']==mode and e.get('stats',{}).get(flag)==value and 'error' not in e]
            if not selected:continue
            clock=sum(e['wall'] for e in selected)/60
            def rate(key):return sum(e['stats'].get(key,0) for e in selected)/clock
            wins=sum(bool(e.get('program')) for e in selected)
            lines.append(f"| {mode} | {label} | {len(selected)} | {rate('valid'):,.1f} | {rate('kept'):,.1f} | {rate('recoveries'):,.1f} | {wins} |")
    return '\n'.join(lines)

def timeline(events, checks, last, score):
    lines=['| Through, Israel time | New jobs | Puzzles | CPU requests | GPU cuts | Job errors | Portfolio |',
           '|---|---:|---:|---:|---:|---:|---:|']
    previous=0
    for check in list(checks)+[last]:
        group=[e for e in events if previous<e['finish']<=check['timestamp']]
        previous=check['timestamp']
        if not group:continue
        total=Counter()
        for e in group:total.update(e.get('stats',{}))
        lines.append(f"| {check['at'][11:19]} | {len(group):,} | {len(set(e['id'] for e in group))} | {total['tried']:,} | {total['searched_cuts']:,} | {sum('error' in e for e in group):,} | {check.get('score',score):,} |")
    return '\n'.join(lines)
