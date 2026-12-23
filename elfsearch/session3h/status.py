"""Read-only review by default. --post records a checkpoint for the next chat review."""
from session import *
def main():
    now=time.time()
    previous=list(rows(S/'reviews.jsonl'))
    last=previous[-1]['timestamp'] if previous else START
    events=history();recent=[r for r in events if r.get('finish',0)>last]
    best=best_rows(events);total,data=replay_all(best)
    print('Israel',stamp(now),'elapsed',round((now-START)/60,1),'remaining min',round((END-now)/60,1))
    print('Independently replayed',total,'changes',{k:len(base[k])-len(v) for k,v in best.items()})
    print('Checkpoint csv exact match', (S/'candidate.csv').exists() and (S/'candidate.csv').read_bytes()==data)
    for name,events2 in (('Total',events),('Since '+stamp(last),recent)):
        print(name,len(events2),'jobs',len({e['id'] for e in events2}),'different rows')
        for m,c in sorted(counts(events2).items()):
            print(' ',m,*(f'{key}={int(c[key])}' for key in ('runs','wall','tried','complete','valid','failed_schedule','kept','walks','groups6to16','joint','joint_built','joint_valid','joint_better','unions','competitive','union_valid','union_shorter','union_best','helper_tries','helper_hits','helper_used','helper_valid','helper_short','pairs_tried','pairs_used','pairs_valid','pairs_short','cross','exchanges','factor','credits','recoveries','picks','searched_cuts','depth_two_pairs','structural_plans','shorter_graphs','matches_outside_cap','allocation_failures','errors','verified_hits') if c.get(key)))
        print('focus',[(m,v['runs'],v.get('kept',0),v.get('searched_cuts',0)) for m,v in counts([e for e in events2 if e['id']=='scored_0345']).items()])
    store=[entry for path in BANK.glob('scored_*.json') for entry in json.loads(path.read_text())]
    print('Bank puzzles',len(list(BANK.glob('scored_*.json'))),'steps relative to incumbent',dict(Counter(-entry['gain'] for entry in store)))
    print('GPU origins',dict(Counter(r.get('origin') for r in events if r['engine']=='metal')),'retries',sum('retry_of' in r for r in events))
    print('Adaptive CPU rates per worker minute')
    for m,c in counts([e for e in recent if 'stage' in e]).items():
        print(m,{k:round(60*c.get(k,0)/max(.01,c.get('wall',0)),2) for k in ('kept','recoveries','failed_schedule')})
    for mode in ('neural','deep'):
        for flag in (0,1):
            experiments=[e for e in recent if e['engine']==mode and e.get('stats',{}).get('clustered')==flag]
            if experiments:
                c=counts(experiments)[mode]
                print('Recent',mode,'shared sampler',flag,'n',len(experiments),'per worker min',{k:round(c.get(k,0)*60/c['wall'],2) for k in ('valid','kept','recoveries','joint','joint_built','joint_valid','joint_better')})
    for mode in ('neural','deep'):
        for flag in (0,1):
            experiments=[e for e in recent if e['engine']==mode and e.get('stats',{}).get('multi')==flag]
            if experiments:
                c=counts(experiments)[mode]
                print('Recent',mode,'three-parent',flag,'n',len(experiments),'per worker minute',{k:round(c.get(k,0)*60/c['wall'],2) for k in ('valid','kept','recoveries','unions','competitive','union_valid','union_shorter','union_best')})
    for mode in ('neural','deep'):
        for flag in (0,1):
            experiments=[e for e in recent if e['engine']==mode and e.get('stats',{}).get('synth')==flag]
            if experiments:
                c=counts(experiments)[mode]
                print('Recent',mode,'new helpers',flag,'n',len(experiments),'per worker minute',{k:round(c.get(k,0)*60/c['wall'],2) for k in ('valid','kept','recoveries','unions','helper_tries','helper_used','helper_valid','helper_short','union_shorter','union_best')})
    for mode in ('neural','deep'):
        for flag in (0,1):
            experiments=[e for e in recent if e['engine']==mode and e.get('stats',{}).get('paired')==flag]
            if experiments:
                c=counts(experiments)[mode]
                print('Recent',mode,'paired helpers',flag,'n',len(experiments),'per worker minute',{k:round(c.get(k,0)*60/c['wall'],2) for k in ('valid','kept','recoveries','pairs_tried','pairs_used','pairs_valid','pairs_short','union_shorter','union_best')})
    for fname in ['screen.jsonl','cpu.jsonl','gpu.jsonl','running.json','checkpoint.json','credit.tsv','watch.json']:
        file=S/fname
        if file.exists():print(fname,'age seconds',int(now-file.stat().st_mtime))
    print('screen completed',sum(1 for _ in rows(S/'screen.jsonl')),'out of 200')
    if (S/'running.json').exists():print('live',json.loads((S/'running.json').read_text()))
    if (S/'routing.json').exists():
        d=json.loads((S/'routing.json').read_text());ids=d.pop('ids');d.pop('ranking');print(d,'puzzles',len(ids),ids[:6])
    print('failures',[(r['id'],r['error']) for r in recent if 'error' in r][-5:])
    if '--post' in sys.argv:record(S/'reviews.jsonl',dict(timestamp=now,at=stamp(now),score=total,completed=len(events),since=len(recent)))
if __name__=='__main__':main()
