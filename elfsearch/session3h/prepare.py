"""Produce a reproducible notebook and an independent session report from completed events."""
from session import *
from review_tables import comparison, timeline
import argparse
dev = ROOT/'santa_dev20'
preview_dir = Path('/private/tmp/elf-3h/preview')
def table(items):
    lines=['| Search | Jobs | Puzzles | Worker min | Attempts | Rebuilt | Accepted | Delayed recoveries | Job errors | Qualifying rows |',
           '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for label, group in items:
        for m,c in sorted(counts(group).items()):
            events=[e for e in group if e['engine']==m]
            n=len({e['id'] for e in events if not e.get('error')})
            h=len({e['id'] for e in events if e.get('program') and improving(e)})
            nums=[c.get(key,0) for key in ('tried','complete','kept','recoveries','errors')]
            lines.append(f"| {label} {m} | {len(events)} | {n} | {c['wall']/60:,.1f} | "+' | '.join(f'{v:,}' for v in nums)+f' | {h} |')
    return '\n'.join(lines)
def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('--preview',action='store_true')
    cli.add_argument('--snapshot',action='store_true',help='prepare a strict live improvement')
    args=cli.parse_args()
    if not args.preview and not args.snapshot:
        assert time.time()>=CUTOFF and json.loads((S/'running.json').read_text()).get('complete')
    screen,cpu,gpu=[list(rows(S/(name+'.jsonl'))) for name in ('screen','cpu','gpu')]
    events=screen+cpu+gpu
    best=best_rows(events)
    score,data=replay_all(best)
    if args.snapshot:assert score<124472
    sha=hashlib.sha256(data).hexdigest()
    preview_dir.mkdir(parents=True,exist_ok=True)
    out=preview_dir if args.preview else S
    export=out/'verified.csv'
    atomic(export,data)
    checked=read_csv(export)
    assert len(checked)==1000 and checked.keys()==base.keys()
    assert sum(len(replay(refs[k],v)) for k,v in checked.items())==score
    cpu_totals=Counter()
    for event in screen+cpu:cpu_totals.update(event.get('stats',{}))
    summary=timeline(events,rows(S/'reviews.jsonl'),dict(timestamp=max(e['finish'] for e in events),at=stamp(max(e['finish'] for e in events))),score)
    study=json.loads((dev/'strategies/six_phase.json').read_text())
    steps=124472-score
    end=stamp(max(r['finish'] for r in events))
    focus=[e for e in events if e['id']=='scored_0345' and 'error' not in e]
    focus_cpu=[e for e in cpu if e['id']=='scored_0345']
    ids={e['id'] for e in events if 'error' not in e}
    g=counts(gpu).get('metal',Counter())
    credit_links=(dev/'STRATEGY_REPORT.md').read_text().split('## v20 · GPU')[1].split('[Deep Rebuild]')[1].split('\n')[0]
    retry=[e for e in gpu if 'retry_of' in e and not e.get('error')]
    original={(e['id'],e['round']):e for e in gpu if 'retry_of' not in e}
    old_lost=sum(original[(e['id'],e['retry_of'])]['stats'].get('matches_outside_cap',0) for e in retry)
    new_lost=sum(e['stats'].get('matches_outside_cap',0) for e in retry)
    overall=counts(cpu)
    helper_test=counts([e for e in cpu if 'synth' in e.get('stats',{})])
    merge_test=counts([e for e in cpu if 'multi' in e.get('stats',{})])
    model=json.loads((S/'routing.json').read_text())['model']
    text=(f"The latest fit used {model['train']:,} training examples and {model['holdout']:,} held-out examples. "
        f"Mean absolute error on the delayed reward was {model['mae']:.4f} against {model['mean_mae']:.4f} for a constant prediction. "
        "Puzzle IDs divisible by five are held out of this fit, including scored_0345. The model measures later recovery and novelty, which can occur without shortening the incumbent." if 'mae' in model else "The latest fit has too few examples to compare against a constant prediction.")
    diff=[]
    for k,v in sorted(best.items()):
        d=validate(k,v)
        winner=next(e for e in sorted(events,key=lambda x:x['finish']) if e['id']==k and e.get('program')==v)
        diff.append(f"- {k} · {len(base[k])} → {len(v)} via {winner['engine']}, {d['added']} new values, {d['removed']} displaced, peak {d['peak']} registers.")
    phases=[(ph,[e for e in cpu if e.get('stage')==ph]) for _,ph,_,_ in timing[:-1]]
    notes=['## Adaptive search on the 124,472 portfolio',
        f"**Verified result.** All 1,000 rows replayed at **{score:,}**. The search saved **{steps:,}** instructions on {len(best)} distinct puzzles against Kaggle submission 59845842. The last recorded job finished at {end}. The search reached {len(ids)} puzzles. The benchmark from the earlier six-phase study is separate from these results.",
        '\n'.join(diff) if diff else "No replacement passed both the strict length test and the structural tests. The export is identical to the official baseline.",
        f"**What changed.** Three-parent crossover increased the rate of distinct scheduled programs in both search modes. None of the first 79,965 merges reduced graph length. We then tested new arithmetic values singly and in pairs. For the full session, {cpu_totals['union_shorter']:,} of {cpu_totals['unions']:,} merged graphs were shorter than the current best before scheduling. This is a diagnostic of the search and does not establish an optimum.",
        "### Progress by review",
        summary,
        f"Across {len(events):,} jobs, the CPU requested {cpu_totals['tried']:,} target reconstructions. The total includes {len(screen):,} matched screen jobs, {len(cpu):,} adaptive CPU jobs and {len(gpu):,} local GPU jobs. Each row above covers one interval. A puzzle can appear in several intervals. The last interval ends when the workers finish.",
        "### Search design and CPU results",
        "**Design.** The 100-puzzle screen mixes ten anchor puzzles, ranked candidates and 20 random exploration cases. Both screen modes get matching seeds and up to 25 seconds per puzzle. Subsequent jobs share a bank of up to eight distinct programs per puzzle. Three search chains exchange complete scheduled programs at temperatures 0.14, 0.62 and 2.25. Each job can keep up to 32 alternatives. The four modes emphasize HYPERWALK, learned state value, neural arithmetic or joint reconstruction. The adaptive allocations and reused starts prevent a controlled head-to-head comparison after the screen.",
        table([('Screen',screen),('Adaptive',cpu)]),
        f"Attempts count graph reconstruction requests. A rebuilt graph still needs register allocation. Accepted changes can be longer or tied. Recovery means a shorter program than an earlier state within six accepted transitions. The adaptive jobs requested {sum(c.get('groups6to16',0) for c in overall.values()):,} groups of 6–16 targets. Some targets may already be available after the cut. The CPU recorded {sum(c.get('failed_schedule',0) for c in overall.values()):,} schedule failures. Worker minutes overlap across jobs.",
        text,
        "### Changes tested during the session",
        "Rates use elapsed worker minutes. Scheduled programs are deduplicated inside each job. Programs can recur in other jobs. An accepted program can tie or exceed the reference length. Shorter results count jobs that returned an eligible improvement. These comparisons include all jobs that finished under each solver revision, including jobs in progress at a review.",
        f"**Shared dependencies.** At the first review all 585 retained alternative starts tied their incumbents. We then assigned about half the new neural and deep jobs, using the seed, to try rebuilding all targets dependent on one internal value. Other jobs retained random groups. Across the assigned jobs, {sum(c.get('joint',0) for c in overall.values()):,} such requests produced {sum(c.get('joint_built',0) for c in overall.values()):,} nonempty graphs and {sum(c.get('joint_valid',0) for c in overall.values()):,} distinct scheduled candidates. The counters exclude four two-second local tests on scored_0345. Those tests all tied at 186. Both groups share the program archive. The comparison is exploratory.",
        comparison(cpu,'clustered',('Random groups', 'Shared groups')),
        f"**Three-parent crossover.** At the one-hour review, the shared-group sampler produced fewer distinct scheduled candidates per worker minute in both modes. We reverted to random groups and assigned about half the new neural and deep jobs to also try combining three complete parent programs. Each merge interleaves topological orders, deduplicates values, then selects arithmetic recipes across the combined inventory. Across {sum(c.get('unions',0) for c in merge_test.values()):,} merges, {sum(c.get('union_valid',0) for c in merge_test.values()):,} produced distinct scheduled candidates. {sum(c.get('union_shorter',0) for c in merge_test.values()):,} graphs were shorter before scheduling. These counts exclude the pilot. The earlier implementation is preserved locally in evolve_shared.cpp. The Kaggle cell uses the later implementation.",
        comparison(cpu,'multi',('Control', 'Three parents')),
        f"**New arithmetic helpers.** Three-parent crossover generated more scheduled candidates but no shorter graph in the first 79,965 merges. At 90 minutes we enabled it for both neural and deep search. In roughly half of the jobs, a second experiment looks for a missing value that can be computed from earlier values and reused across distinct target dependencies. It rebuilds the full target closure and reschedules it. Across {sum(c.get('helper_tries',0) for c in helper_test.values()):,} attempts, {sum(c.get('helper_used',0) for c in helper_test.values()):,} used a new helper, {sum(c.get('helper_valid',0) for c in helper_test.values()):,} were distinct valid candidates within their jobs, and {sum(c.get('helper_short',0) for c in helper_test.values()):,} had fewer steps before scheduling. Pilot runs are excluded. The source used for the earlier crossover test is preserved in evolve_union.cpp.",
        comparison(cpu,'synth',('Three parents', 'New helpers')),
        f"**Paired arithmetic helpers.** At two hours, no single helper had reduced the best graph length. The final experiment compares single-helper synthesis with an option to add two shared values jointly. Each tested pair spans at least three target dependencies and can displace an ancestor required by either original branch. We recompute the complete target closure for each pair and require two surviving uses per helper. Among {sum(c.get('pairs_tried',0) for c in overall.values()):,} pair evaluations, {sum(c.get('pairs_used',0) for c in overall.values()):,} were selected for further checks, {sum(c.get('pairs_valid',0) for c in overall.values()):,} produced distinct scheduled candidates within their jobs and {sum(c.get('pairs_short',0) for c in overall.values()):,} were shorter before scheduling. The previous implementation is preserved in evolve_single.cpp. The fresh Kaggle CPU checks below use the final solver.",
        comparison(cpu,'paired',('Single helper', 'Pair option')),
        "### GPU results and focus puzzle",
        f"**GPU.** The separate Metal worker completed {len(gpu)-g.get('errors',0):,} jobs with {g.get('errors',0)} job errors. It searched {g.get('searched_cuts',0):,} shared-helper cuts and evaluated {g.get('depth_two_pairs',0):,} depth-two pairs. {sum(e.get('origin')=='archive' for e in gpu):,} starts used the CPU archive. {g.get('matches_outside_cap',0):,} matches exceeded the return cap and {g.get('allocation_failures',0):,} plans failed allocation. These limits leave some possibilities untested.",
        f"**GPU follow-up.** We repeated {len(retry)} capped jobs with the same starting programs and seeds, raising the match limit from 20,000 to at most 200,000. Truncation across those jobs changed from {old_lost:,} to {new_lost:,} matches. The repeats produced {sum(bool(e.get('program')) for e in retry)} qualifying results. All GPU counters above include the original jobs and the repeats.",
        f"**Focus puzzle.** Across {len(focus)} completed jobs, scored_0345 started from a 186-step reference. Its best eligible length was {len(best.get('scored_0345',base['scored_0345']))}. The GPU searched {sum(e.get('stats',{}).get('searched_cuts',0) for e in focus):,} cuts on this puzzle.",
        table([('Focus screen',[e for e in screen if e['id']=='scored_0345']),('Focus adaptive',focus_cpu)]),
        "**Validation.** Changes must introduce at least two values and displace at least five. Every proposed replacement and all 1,000 rows of the final CSV pass both ElfVM and a second independent arithmetic replay against the competition puzzles. The Kaggle export repeats the ElfVM check. Only a strict reduction can trigger a submission. The local counters and the fresh Kaggle checks cover different budgets.",
        "**Optional Dev-20 check.** The experimental results now use a separate variable so the standalone audit remains callable. We tested the optional section locally on the release preview. All 20 programs passed both checkers at 8,190 instructions in total, against 4,549 for the frozen reference. No program won. These 20 results are separate from the competition CSV.",
        "### Credits",
        study['notes'][-1],
        "**GPU sources.** The shared-helper experiments extend the earlier implementation inspired by goodpjw2008, Nagi and xinzex. [Deep Rebuild]"+credit_links]
    report='# Santa 2026 · Three-hour search\n\n'+'\n\n'.join(notes+['## CPU jobs by launch phase',table(phases),'## Reproducibility',f'Verified CSV SHA-256 `{sha}`. The logs in this directory retain the seed, wall time, counters and outcomes for each job. See [the review log](REVIEW.md) for intermediate comparisons and allocation changes. The session began at {stamp(START)}. Search ends at {stamp(CUTOFF)}. The remaining 20 minutes are reserved for verification and reporting.'])+'\n'
    atomic(out/'REPORT.md',report)
    native=(S/'evolve.cpp').read_text()
    study['adaptive_session']=dict(native=native,sha256=hashlib.sha256(native.encode()).hexdigest(),score=score,
        coefficients=(S/'value.txt').read_text() if (S/'value.txt').exists() else '0 '*16)
    study['notes']=notes+study['notes']
    strategy=(out if args.preview else dev/'strategies')/'session3h.json'
    atomic(strategy,study)
    args2=['--preview-dir',str(out/'kaggle')] if args.preview else []
    subprocess.run([sys.executable,'-B',str(dev/'build_notebook.py'),str(DATA),str(ROOT/'submission_124484.csv'),
                    '--submission',str(export),'--expected-score',str(score),'--strategy',str(strategy),*args2],check=True,cwd=ROOT)
    if not args.preview:
        log=dev/'STRATEGY_REPORT.md'
        start='<!-- session3h start -->';stop='<!-- session3h end -->'
        content=log.read_text()
        section=start+'\n'+'\n\n'.join(notes)+'\n\n[Detailed results](../elfsearch/session3h/REPORT.md)\n'+stop
        if start in content:content=content.split(start)[0]+section+content.split(stop)[1]
        else:content=content.rstrip()+'\n\n'+section+'\n'
        atomic(log,content)
    atomic(out/'package.json',dict(score=score,sha256=sha,at=stamp(),events=len(events),preview=args.preview))
    print('Prepared',score,len(events),sha)
if __name__=='__main__':main()
