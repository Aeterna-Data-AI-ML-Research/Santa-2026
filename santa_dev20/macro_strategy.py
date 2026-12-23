"""Train a cut scorer and test whole dependency-region reconstruction."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
import json
from math import log, sqrt
from pathlib import Path
import random
from types import SimpleNamespace

from benchmark import DEV20_IDS, ElfVM, compile_engine, read_puzzles


def replay_values(puzzle, program):
    registers = [*puzzle.starts, *([None]*(puzzle.registers-len(puzzle.starts)))]
    values = list(puzzle.starts)
    recipes = {}
    for op, a, b, dest in program:
        left, right = registers[a], registers[b]
        if op == "+":
            out = left+right
        elif op == "-":
            out = left-right
        elif op == "*":
            out = left*right
        else:
            out = left//right
        registers[dest] = out
        recipes.setdefault(out,(op,left,right,out))
        values.append(out)
    for start in puzzle.starts:
        recipes.pop(start,None)
    return list(recipes.values()), values


def describe_nodes(puzzle, original):
    parents, children, reach, depth = {}, defaultdict(list), {}, {}
    positions = {v:i for i,(_,_,_,v) in enumerate(original)}
    targets = set(puzzle.targets)
    for _,a,b,v in original:
        parents[v] = (a,b)
        children[a].append(v)
        children[b].append(v)
        depth[v] = 1+max(depth.get(a,0),depth.get(b,0))
        reach[v] = reach.get(a,set())|reach.get(b,set())|{v}
    outputs = {v:{v}&targets for v in positions}
    node_rows = {}
    for _,a,b,v in reversed(original):
        for operand in {a,b}:
            if operand in outputs:
                outputs[operand].update(outputs[v])
        position = positions[v]
        last = max((positions[child] for child in children[v]),default=position)
        node_rows[v] = (
            v.bit_length()/puzzle.limit.bit_length(), position/len(positions),
            (last-position)/len(positions), len(set(children[v])), depth[v],
            len(reach[v]),len(outputs[v]),len(outputs[v])/max(1,len(reach[v])),int(v in targets),
        )
    return positions, parents, children, node_rows


def take_cut(kind, seed, width, positions, parents, children, rows):
    position = positions[seed]
    if kind == "band":
        return set(sorted(positions,key=lambda v:(abs(v.bit_length()-seed.bit_length()),
                                                  abs(positions[v]-position)))[:width])
    if kind == "span":
        return set(sorted(positions,key=lambda v:(abs(positions[v]-position)/(1+3*rows[v][2]),
                                                  -rows[v][2]))[:width])
    cut, pending = set(), [seed]
    while pending and len(cut)<width:
        value = pending.pop()
        if value not in positions or value in cut:
            continue
        cut.add(value)
        pending = sorted(set(pending)|set(parents[value])|set(children[value]),
                         key=lambda v:abs(positions.get(v,position)-position),reverse=True)
    if len(cut)<width:
        nearest = sorted(positions.keys()-cut,key=lambda v:abs(positions[v]-position))
        cut.update(nearest[:width-len(cut)])
    return cut


def make_catalog(engine, puzzle, values):
    import subprocess
    pool = sorted(set(values))
    header = (puzzle.limit,len(pool),len(puzzle.targets),38)
    result = subprocess.run([str(engine)],check=True,timeout=25,capture_output=True,text=True,
                            input=" ".join(map(str,(*header,*pool,*puzzle.targets))))
    catalog = defaultdict(list)
    for row in result.stdout.splitlines():
        op,a,b,v = row.split()
        catalog[int(v)].append((op,int(a),int(b),int(v)))
    return catalog


def reachable_layers(catalog, stable, blocked):
    visible = set(stable)
    options = {v:r for v,r in catalog.items() if v not in stable and v not in blocked}
    order = {}
    frontier = set(visible)
    for _ in range(40):
        next_layer = {}
        for value, choices in options.items():
            valid = [r for r in choices if r[1] in visible and r[2] in visible
                     and (r[1] in frontier or r[2] in frontier)]
            if valid:
                next_layer[value] = valid
        if not next_layer:
            break
        frontier = set(next_layer)
        visible.update(frontier)
        order.update(next_layer)
        for value in next_layer:
            del options[value]
    rank = {v:i+1 for i,v in enumerate(order)}
    return {v:[r for r in catalog[v] if all(a in stable or rank.get(a,rank[v])<rank[v]
                                          for a in r[1:3])]
            for v in order}


def emit_graph(puzzle, recipes, rng):
    from collections import Counter, defaultdict
    users, wait, remaining = defaultdict(list), {}, Counter()
    for v,(_,a,b,_) in recipes.items():
        wait[v] = int(a in recipes)+int(b in recipes)
        users[a].append(v)
        users[b].append(v)
        remaining.update((a,b))
    starts = {v:i for i,v in enumerate(puzzle.starts) if remaining[v]}
    for _ in range(15):
        todo, refs = wait.copy(),remaining.copy()
        registers = starts.copy()
        free = sorted(set(range(puzzle.registers))-set(registers.values()))
        ready = [v for v in todo if not todo[v]]
        rank = {v:rng.random() for v in recipes}
        program = []
        while ready:
            def priority(value):
                _,a,b,_ = recipes[value]
                drops = (refs[a]==2) if a==b else ((refs[a]==1)+(refs[b]==1))
                return (not free and not drops, (refs[value]>0)-drops, rank[value])
            v = min(ready,key=priority)
            ready.remove(v)
            op,a,b,_ = recipes[v]
            ra,rb = registers[a],registers[b]
            for arg in (a,b):
                refs[arg] -= 1
                if not refs[arg]:
                    free.append(registers.pop(arg))
            if not free:
                break
            program.append([op,ra,rb,free[-1]])
            if refs[v]:
                registers[v] = free.pop()
            for user in users[v]:
                todo[user] -= 1
                if not todo[user]:
                    ready.append(user)
        if len(program)==len(recipes):
            return program
    return None


def repair(puzzle, original, cut, catalog, rng, minimum_novel=12):
    retained = [r for r in original if r[3] not in cut]
    stable = set(puzzle.starts)
    for _,a,b,v in retained:
        if a in stable and b in stable:
            stable.add(v)
    need = ((set(puzzle.targets)|{a for r in retained for a in r[1:3]}) & cut)
    blocked = {r[3] for r in retained} - stable
    if not need:
        return None,-1.0
    layers = reachable_layers(catalog,stable,blocked)
    if not need <= layers.keys():
        return None,-1.0 + 0.5*len(need & layers.keys())/len(need)
    values = list(layers)
    bits = {v:1<<i for i,v in enumerate(values)}
    best = None
    old = {r[3] for r in original}|set(puzzle.starts)
    new = sum(bits[v] for v in values if v not in old)
    preferred = sum(bits[v] for v in cut if v in bits)
    tried = set()
    proxy = -1.0
    for iteration in range(12):
        graph, support = {}, dict.fromkeys(stable,0)
        bias = (preferred if iteration%3==0 else new if iteration%3==1 else 0)
        bonus = rng.randrange(3,10)
        for v in values:
            def score(r):
                union = support[r[1]]|support[r[2]]
                return 10*(union&~bias).bit_count()+bonus*(union&bias).bit_count()+rng.random()*2
            graph[v] = min(layers[v],key=score)
            _,a,b,_ = graph[v]
            support[v] = support[a]|support[b]|bits[v]
        used = 0
        for v in need:
            used |= support[v]
        needed_values = used.bit_count()
        novel_values = (used&new).bit_count()
        proxy = max(proxy, (len(cut)-needed_values)/len(cut)
                    - 0.35*max(0,minimum_novel-novel_values)/minimum_novel)
        if needed_values >= len(cut) or novel_values<minimum_novel or used in tried:
            continue
        tried.add(used)
        assembled = {r[3]:r for r in retained}
        assembled.update((v,graph[v]) for v in values if used&bits[v])
        program = emit_graph(puzzle,assembled,rng)
        if program is not None and (best is None or len(program)<len(best)):
            ElfVM.verify(puzzle,program)
            best = program
    return best,proxy


def train_stumps(rows, rounds=25):
    """Fit squared-error boosted regression stumps to replayed cut rewards."""
    if not rows:
        return []
    import numpy as np
    x = np.array([row[0] for row in rows])
    y = np.array([row[1] for row in rows])
    prediction = np.full(len(y),y.mean())
    tree = []
    for _ in range(rounds):
        missing = y-prediction
        variance = np.square(missing).sum()
        best = None
        for column in range(x.shape[1]):
            for threshold in np.quantile(x[:,column],[0.2,0.4,0.6,0.8]):
                low = x[:,column]<=threshold
                if not low.any() or low.all():
                    continue
                means = missing[low].mean(),missing[~low].mean()
                adjustments = np.where(low,*means)
                loss = np.square(missing-adjustments).sum()
                if best is None or loss<best[0]:
                    best = (loss,column,threshold,means,adjustments)
        if best is None or best[0]>=variance-1e-10:
            break
        _,column,threshold,(a,b),adjustments = best
        tree.append((column,float(threshold),float(0.20*a),float(0.20*b)))
        prediction += 0.20*adjustments
    return tree


def cut_features(kind,seed,cut,rows):
    return [*rows[seed],sum(rows[v][2] for v in cut)/len(cut), sum(rows[v][-1] for v in cut),
            ("band","hub","span").index(kind)]


def cut_task(case):
    puzzle,program,engine,tree,learn = case
    ElfVM.verify(puzzle,program)
    original,values = replay_values(puzzle,program)
    positions,parents,children,rows = describe_nodes(puzzle,original)
    rng = random.Random(puzzle.id)
    if len(positions)<32:
        return puzzle.id,[],[],None
    catalog = make_catalog(engine,puzzle,values)
    arms = ("band","hub","span")
    recipes = []
    for kind in arms:
        for seed in rng.sample(list(positions),min(16,len(positions))):
            width = rng.choice((20,28,36,40))
            cut = take_cut(kind,seed,width,positions,parents,children,rows)
            x = cut_features(kind,seed,cut,rows)
            prior = sum(a if x[j]<=threshold else b for j,threshold,a,b in tree)
            recipes.append((kind,prior,x,cut))
    rewards, visits = Counter(),Counter()
    observations, log_rows = [],[]
    best = None
    for turn in range(6 if learn else 9):
        eligible = [entry for entry in recipes if len(entry[3])>=20]
        if not eligible:
            break
        priority = lambda r: float("inf") if not visits[r[0]] else (
            r[1]+rewards[r[0]]/visits[r[0]]+0.75*sqrt(2*log(turn+1)/visits[r[0]]))
        chosen = max(eligible,key=priority)
        recipes.remove(chosen)
        kind,_,x,cut = chosen
        candidate,proxy = repair(puzzle,original,cut,catalog,rng,12)
        gain = len(program)-len(candidate) if candidate else 0
        visits[kind] += 1
        rewards[kind] += gain
        observations.append((x,gain+proxy))
        log_rows.append({"kind":kind,"cut":len(cut),"saved":gain,"repair_proxy":round(proxy,6)})
        if candidate and (best is None or len(candidate)<len(best)):
            best = candidate
    return puzzle.id,observations,log_rows,best


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("puzzles","practice","baseline","training","out"):
        cli.add_argument("--"+name,type=Path,required=True)
    cli.add_argument("--workers",type=int,default=6)
    args = cli.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    engine = args.out/"bridge_catalog"
    compile_engine(Path(__file__).resolve().parent.parent/"bridge_catalog.cpp",engine)
    source = json.loads(args.training.read_text())
    train = {row["id"]:row["program"] for row in source["practice_programs"] if "program" in row}
    practice = read_puzzles(args.practice,train)
    scored = read_puzzles(args.puzzles,DEV20_IDS)
    with args.baseline.open(newline="",encoding="utf-8-sig") as handle:
        programs = {row["id"]:json.loads(row["program"]) for row in csv.DictReader(handle)
                    if row["id"] in scored}
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        training = list(pool.map(cut_task,[(practice[k],v,engine,[],True) for k,v in train.items()]))
        tree = train_stumps([row for _,observations,_,_ in training for row in observations])
        tests = list(pool.map(cut_task,[(scored[k],programs[k],engine,tree,False) for k in DEV20_IDS]))
    wins = {k:len(programs[k])-len(p) for k,_,_,p in tests if p is not None}
    reference = sum(map(len,programs.values()))
    stats = {"training_puzzles":len(train),"training_cuts":sum(len(r[2]) for r in training),
             "training_improvements":sum(row["saved"]>0 for r in training for row in r[2]),
             "scored_cut_count":sum(len(r[2]) for r in tests),
             "operator_counts":dict(Counter(row["kind"] for r in tests for row in r[2])),
             "distinct_repair_labels":len({round(y,6) for r in training for _,y in r[1]}),
             "tree":tree}
    summary = {"puzzles":len(scored),"verified":len(scored),"on_reference":len(scored),
               "ops":reference-sum(wins.values()),"reference_ops":reference,"wins":wins}
    outcome = {"strategy":"macro","configurations":{},"metrics":stats,"summary":summary,
               "macro_fixture":programs,"macro_results":[{"id":k,"cuts":log,"program":p}
                                                       for k,_,log,p in tests]}
    (args.out/"outcome.json").write_text(json.dumps(outcome,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"summary":summary,"metrics":stats}),flush=True)


if __name__ == "__main__":
    main()
