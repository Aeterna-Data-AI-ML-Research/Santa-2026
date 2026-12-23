"""Rank six-target dependency cuts and independently replay their reconstructions."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
from itertools import combinations
import json
from pathlib import Path
import random
import subprocess

from benchmark import ElfVM, compile_engine, read_puzzles
from macro_strategy import emit_graph
from portfolio import SCORED_IDS, verify_portfolio


def numeric_trace(puzzle, program):
    registers = [*puzzle.starts, *([None] * (puzzle.registers - len(puzzle.starts)))]
    ancestry = [0] * puzzle.registers
    trace, target_masks = [], {}
    goals = set(puzzle.targets) - set(puzzle.starts)
    for index, (op, a, b, dest) in enumerate(program):
        x, y = registers[a], registers[b]
        if op == "+":
            value = x + y
        elif op == "-":
            value = x - y
        elif op == "*":
            value = x * y
        else:
            value = x // y
        mask = ancestry[a] | ancestry[b] | (1 << index)
        ancestry[dest] = mask
        registers[dest] = value
        trace.append((op, x, y, value))
        if value in goals:
            target_masks.setdefault(value, mask)
    if target_masks.keys() != goals:
        raise ValueError(f"{puzzle.id}: incomplete target ancestry")
    return trace, target_masks


def distinct_recipes(trace, starts):
    known = set(starts)
    result = []
    for recipe in trace:
        if recipe[3] not in known:
            result.append(recipe)
            known.add(recipe[3])
    return result


def groups_of_six(target_masks, count, beam_width):
    """Beam-rank groups by the instructions used exclusively by their targets."""
    keys = tuple(sorted(target_masks))
    if len(keys) < 6:
        return []
    users = defaultdict(int)
    for i, target in enumerate(keys):
        mask = target_masks[target]
        while mask:
            bit = mask & -mask
            users[bit] |= 1 << i
            mask ^= bit
    histogram = Counter(mask for mask in users.values() if mask.bit_count() <= 6)
    scored = [(bits, weight, bits.bit_count()) for bits, weight in histogram.items()]

    def priority(group, size):
        exact, open_score = 0, 0.0
        for mask, weight, arity in scored:
            missing = (mask & ~group).bit_count()
            if not missing:
                exact += weight
            elif missing <= 6-size:
                open_score += weight*(arity-missing)/(4*missing+4)
        return exact + open_score, exact

    beam = [0]
    for size in range(1,7):
        variants = {group | (1<<i) for group in beam for i in range(len(keys)) if not group & (1<<i)}
        beam = sorted(variants,key=lambda g: (*priority(g,size),g),reverse=True)[:beam_width]
    selected = []
    for group in beam:
        if any((group&prior).bit_count()>=5 for prior in selected) and len(beam)>count:
            continue
        selected.append(group)
        if len(selected)>=count:
            break
    if len(selected)<count:
        selected.extend(g for g in beam if g not in selected)
    return [(tuple(v for i,v in enumerate(keys) if group & (1<<i)),priority(group,6)[1])
            for group in selected[:count]]


def cut_trials(puzzle, trace, target_masks, groups, keep_pairs, minimum_cut):
    trials = []
    old_count = len(distinct_recipes(trace,puzzle.starts))
    for group,exclusive in groups:
        if exclusive<minimum_cut:
            continue
        selections = []
        for kept in combinations(group,2):
            dropped = set(group)-set(kept)
            retained = 0
            for target,mask in target_masks.items():
                if target not in dropped:
                    retained |= mask
            partial=distinct_recipes((r for pc,r in enumerate(trace) if retained & (1<<pc)),puzzle.starts)
            observed={r[3] for r in partial}|set(puzzle.starts)
            missing = tuple(sorted(dropped-observed))
            removed = old_count-len(partial)
            if len(missing)==4 and removed>=minimum_cut:
                selections.append((removed,missing,partial,kept))
        selections.sort(key=lambda pair:(-pair[0],pair[1]))
        if selections:
            selected = [selections[0]]
            if keep_pairs>1 and len(selections)>1:
                selected.extend(selections[1::max(1,(len(selections)-1)//(keep_pairs-1))][:keep_pairs-1])
            trials.extend((missing,partial,removed,kept) for removed,missing,partial,kept in selected)
    return trials


def native_payload(puzzle, original, donors, trials, settings):
    seed = settings["seed"] + sum(ord(x)*(i+1) for i,x in enumerate(puzzle.id))
    header = (puzzle.limit,seed,len(puzzle.starts),len(puzzle.targets),len(donors),len(trials),
              settings["shifts"],settings["factors"],settings["exposure"],settings["passes"],
              settings["rewrites"],len(original)+12,settings["novelty"])
    lines = [" ".join(map(str, row)) for row in (header,puzzle.starts,puzzle.targets)]

    def append_graph(graph):
        lines.append(str(len(graph)))
        lines.extend(" ".join(map(str,recipe)) for recipe in graph)

    append_graph(original)
    for donor in donors:
        append_graph(donor)
    for targets,retained,_,_ in trials:
        lines.append(" ".join(map(str,(len(targets),*targets))))
        append_graph(retained)
    return "\n".join(lines)+"\n"


def run_case(case):
    puzzle,program,donor_rows,engine,settings = case
    ElfVM.verify(puzzle,program)
    trace,masks = numeric_trace(puzzle,program)
    original = distinct_recipes(trace,puzzle.starts)
    groups = groups_of_six(masks,settings["groups"],settings["group_beam"])
    trials = cut_trials(puzzle,trace,masks,groups,settings["keep_pairs"],settings["minimum_cut"])
    stats = {"ranked_groups":len(groups),"largest_six_cut":max((n for _,n in groups),default=0),
             "max_four_cut":max((n for _,_,n,_ in trials),default=0),"eligible":int(bool(trials))}
    if not trials:
        return puzzle.id,None,stats
    donors = []
    seen_numeric = {frozenset(r[3] for r in original)}
    for donor in donor_rows:
        ElfVM.verify(puzzle,donor)
        donor_trace,_ = numeric_trace(puzzle,donor)
        recipes = distinct_recipes(donor_trace,puzzle.starts)
        signature = frozenset(r[3] for r in recipes)
        if signature not in seen_numeric:
            seen_numeric.add(signature)
            donors.append(recipes)
    try:
        completed = subprocess.run([str(engine)],input=native_payload(puzzle,original,donors,trials,settings),
                                   capture_output=True,check=True,text=True,timeout=settings["timeout"])
    except subprocess.TimeoutExpired:
        stats["timeouts"] = 1
        return puzzle.id,None,stats
    stdout = iter(completed.stdout.splitlines())
    names = ("attempts","stages","exposed_values","offset_entries","offset_probes","arithmetic_routes",
             "completed_rebuilds","successful_rewrites","short_graphs","material_rebuilds",
             "completed_cuts","best_graph_gap")
    stats.update(zip(names,map(int,next(stdout).split()),strict=True))
    if stats["best_graph_gap"]==999:
        del stats["best_graph_gap"]
    old = {r[3] for r in original}|set(puzzle.starts)
    original_support = {t:{row[3] for j,row in enumerate(trace) if masks[t] & (1<<j)}
                        for t in masks}
    rng = random.Random(settings["seed"]+sum(map(ord,puzzle.id)))
    best = None
    for _ in range(stats["short_graphs"]):
        count = int(next(stdout))
        graph = {}
        for _ in range(count):
            op,a,b,v = next(stdout).split()
            graph[int(v)]=(op,int(a),int(b),int(v))
        if len(graph)!=count:
            raise ValueError(f"{puzzle.id}: native candidate has multiple output definitions")
        candidate = emit_graph(puzzle,graph,rng)
        if candidate is None:
            stats["register_rejections"] = stats.get("register_rejections",0)+1
            continue
        peak = ElfVM.verify(puzzle,candidate)
        cand_trace,cand_masks = numeric_trace(puzzle,candidate)
        fresh = {row[3] for row in cand_trace}-old
        changed = sum(1 for t,mask in cand_masks.items()
                      if any(r[3] not in original_support[t] for j,r in enumerate(cand_trace) if mask & (1<<j)))
        if len(candidate)>=len(program) or len(fresh)<settings["novelty"] or changed<4:
            stats["structural_rejections"] = stats.get("structural_rejections",0)+1
            continue
        if best is None or len(candidate)<len(best):
            best = candidate
            stats["improved_novel_values"] = len(fresh)
            stats["improved_changed_branches"] = changed
            stats["improved_peak_live"] = peak
    if next(stdout,None) is not None:
        raise ValueError(f"{puzzle.id}: unrecognized native output")
    return puzzle.id,best,stats


def known_control(puzzle, before, after):
    before_peak = ElfVM.verify(puzzle,before)
    after_peak = ElfVM.verify(puzzle,after)
    old,old_masks = numeric_trace(puzzle,before)
    new,new_masks = numeric_trace(puzzle,after)
    old_values = {r[3] for r in old}
    new_values = {r[3] for r in new}
    old_cones = {key:{r[3] for i,r in enumerate(old) if mask & (1<<i)} for key,mask in old_masks.items()}
    changed = sum(any(r[3] not in old_cones[key] for i,r in enumerate(new) if mask & (1<<i))
                  for key,mask in new_masks.items())
    exclusive = groups_of_six(old_masks,1,64)[0][1]
    return {"id":puzzle.id,"before":len(before),"after":len(after),"novel_values":len(new_values-old_values),
            "removed_values":len(old_values-new_values),"before_peak":before_peak,"after_peak":after_peak,
            "changed_branches":changed,"largest_six_cut":exclusive}


def read_program_rows(path):
    csv.field_size_limit(131_072)
    with Path(path).open(newline="",encoding="utf-8-sig") as file:
        for row in csv.DictReader(file):
            yield row["id"],json.loads(row["program"])


def update_totals(totals, stats):
    for key,value in stats.items():
        if key in ("largest_six_cut", "max_four_cut"):
            totals[key] = max(totals[key], value)
        elif key=="best_graph_gap":
            totals[key] = min(totals.get(key,value),value)
        else:
            totals[key] += value


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("puzzles",type=Path)
    cli.add_argument("baseline",type=Path)
    cli.add_argument("out",type=Path)
    cli.add_argument("--donor",type=Path,action="append",default=[])
    cli.add_argument("--sample",type=int,default=0)
    cli.add_argument("--ids",nargs="+")
    cli.add_argument("--workers",type=int,default=8)
    cli.add_argument("--groups",type=int,default=3)
    cli.add_argument("--group-beam",type=int,default=64)
    cli.add_argument("--keep-pairs",type=int,default=1)
    cli.add_argument("--minimum-cut",type=int,default=20)
    cli.add_argument("--shifts",type=int,default=2800)
    cli.add_argument("--factors",type=int,default=72)
    cli.add_argument("--exposure",type=int,default=120)
    cli.add_argument("--passes",type=int,default=2)
    cli.add_argument("--rewrites",type=int,default=4)
    cli.add_argument("--novelty",type=int,default=12)
    cli.add_argument("--seed",type=int,default=20261214)
    cli.add_argument("--timeout",type=int,default=30)
    args = cli.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    engine = args.out.resolve()/"six_target"
    compile_engine(Path(__file__).with_name("six_target.cpp"),engine)
    portfolio = dict(read_program_rows(args.baseline))
    baseline = sum(map(len,portfolio.values()))
    verify_portfolio(args.puzzles,args.baseline.read_bytes(),baseline)
    ranked = sorted(SCORED_IDS,key=lambda k:(len(portfolio[k]),k))
    if args.ids:
        selected = list(dict.fromkeys(args.ids))
    elif args.sample:
        right = min(720,len(ranked))
        selected = [ranked[-right+i*right//args.sample] for i in range(args.sample)]
    else:
        selected = ranked
    puzzles = read_puzzles(args.puzzles,selected)
    donors = defaultdict(list)
    for file in args.donor:
        for key,program in read_program_rows(file):
            if key in puzzles and program!=portfolio[key] and len(program)<=len(portfolio[key])+6:
                donors[key].append(program)
    settings = {key:getattr(args,key) for key in (
        "groups","group_beam","keep_pairs","minimum_cut","shifts","factors","exposure","passes",
        "rewrites","novelty","seed","timeout")}
    cases = [(puzzles[k],portfolio[k],donors[k],engine,settings) for k in selected]
    rows,totals = [],Counter()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for index,(key,program,stats) in enumerate(pool.map(run_case,cases),1):
            gain = len(portfolio[key])-len(program) if program else 0
            rows.append({"id":key,"gain":gain,"stats":stats,"program":program})
            update_totals(totals,stats)
            if gain:
                portfolio[key]=program
            if gain or index%20==0 or index==len(cases):
                print(f"{index}/{len(cases)} {key} saved={gain} {dict(totals)}",flush=True)
    savings = sum(r["gain"] for r in rows)
    out = args.out/"submission.csv"
    with out.open("w",newline="",encoding="utf-8") as file:
        writer=csv.writer(file,lineterminator="\n")
        writer.writerow(("id","program"))
        for key,program in portfolio.items():
            writer.writerow((key,json.dumps(program,separators=(",",":"))))
    verify_portfolio(args.puzzles,out.read_bytes(),baseline-savings)
    result = {"baseline":baseline,"score":baseline-savings,"savings":savings,"settings":settings,
              "puzzles":len(selected),"metrics":dict(totals),"results":rows}
    (args.out/"evidence.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(f"Replayed 1,000 programs at {baseline-savings:,}. "
          f"Saved {savings:,} across {sum(bool(r['gain']) for r in rows):,} puzzles.",flush=True)


if __name__=="__main__":
    main()
