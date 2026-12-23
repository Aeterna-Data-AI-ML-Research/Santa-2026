"""Replace a complete magnitude-bounded arithmetic layer using exact synthesis."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from math import gcd
from pathlib import Path
import random
import time

from joint_cones import emit
from optimize import load_programs, load_puzzles, replay, write_submission
from regrow import value_recipes


def operations(a, b, cap):
    if a+b <= cap:
        yield a+b, ('+', a, b, a+b)
    if a*b <= cap:
        yield a*b, ('*', a, b, a*b)
    if a != b:
        large, small = max(a,b), min(a,b)
        if large-small <= cap:
            yield large-small, ('-', large, small, large-small)
        if large % small == 0 and large//small <= cap:
            yield large//small, ('/', large, small, large//small)
    else:
        yield 1, ('/', a, b, 1)


def cut(puzzle, program, cap):
    inside = set(puzzle.starts)
    removed, retained = [], []
    for recipe in program:
        _, a, b, v = recipe
        if v <= cap and a in inside and b in inside:
            inside.add(v)
            removed.append(recipe)
        else:
            retained.append(recipe)
    reading = {source for _, left, right, _ in retained for source in (left, right)}
    need = ((reading | puzzle.targets) & inside) - set(puzzle.starts)
    return removed, retained, need


def deduce_candidates(puzzle, old, need, donor_values, cap, extra=110):
    roots = set(puzzle.starts) | {row[3] for row in old}
    possible = Counter()
    available = sorted(roots)
    for i, a in enumerate(available):
        for b in available[:i+1]:
            for value, _ in operations(a,b,cap):
                if value not in roots:
                    possible[value] += 1
    feedback = Counter()
    for required in need:
        for a in available:
            for value, _ in operations(required,a,cap):
                if value in possible:
                    feedback[value] += 4
        for other in need:
            divisor = gcd(required, other)
            if 1 < divisor < required:
                feedback[divisor] += 2
                feedback[required//divisor] += 2
    for value, frequency in donor_values.items():
        if value <= cap and value not in roots:
            feedback[value] += 3 + min(3,frequency)
    focus = set(range(1,min(cap,28)+1))
    focus.update(value for value, n in (possible + feedback).most_common(extra))
    return sorted(roots | focus)


def scaled_skeleton(puzzle, graph, need, limit):
    """Generate exact arithmetic candidates by factoring whole graph regions."""
    known = set(puzzle.starts) | {recipe[3] for recipe in graph}
    factors = Counter()
    for op, left, right, value in graph:
        if op == "*":
            factors.update(x for x in (left, right) if 2 <= x <= 32768)
        elif op == "/" and 2 <= right <= 32768:
            factors[right] += 1
    factors.update(x for x in range(2, 18) if x in known)
    axes = [v for v, _ in factors.most_common(24)]
    ranking = Counter()

    for scale in axes:
        weight = 1 + min(4, factors[scale])
        divided = {value: value // scale for value in known if value >= scale and value % scale == 0}
        for original, smaller in divided.items():
            if smaller not in known:
                ranking[smaller] += weight + (2 if original in need else 0)
        for op, a, b, out in graph:
            if out not in divided:
                continue
            if op in ("+", "-"):
                eligible = a in divided and b in divided
            elif op == "*":
                eligible = a in divided or b in divided
            else:
                eligible = a in divided
            if eligible and divided[out] not in known:
                ranking[divided[out]] += weight
                for operand in (a, b):
                    if operand in divided and divided[operand] not in known:
                        ranking[divided[operand]] += weight

    shifts = Counter()
    for op, a, b, out in graph:
        if op in ("+", "-"):
            delta = min(a, b) if op == "+" else b
            if 1 <= delta <= 250000:
                shifts[delta] += 1
    for shift, occurrences in shifts.most_common(14):
        if occurrences < 2:
            continue
        for op, a, b, out in graph:
            if op not in ("+", "-"):
                continue
            for value in (a, out):
                for translated in (value - shift, value + shift):
                    if 0 < translated <= puzzle.limit and translated not in known:
                        ranking[translated] += occurrences
    return {value for value, _ in ranking.most_common(limit)}


def recipe_graph(pool, starts, cap):
    recipes = defaultdict(set)
    keep = set(pool)
    for i, a in enumerate(pool):
        for b in pool[:i+1]:
            for value, recipe in operations(a,b,cap):
                if value in keep and value not in starts and value not in (a,b):
                    recipes[value].add(recipe)

    depth = {value: 0 for value in starts}
    pending = set(recipes)
    iteration = 0
    while pending:
        layer = {value for value in pending if any(a in depth and b in depth
                 for _,a,b,_ in recipes[value])}
        if not layer:
            break
        iteration += 1
        depth.update(dict.fromkeys(layer,iteration))
        pending.difference_update(layer)
    return {value: sorted(recipe for recipe in recipes[value] if recipe[1] in depth and recipe[2] in depth)
            for value in sorted(depth.keys()-starts)}, depth


def compile_candidate(puzzle, original, retained, layer, randomizer):
    original_rank = {recipe[3]: i for i, recipe in enumerate(original)}
    demand = set(puzzle.targets) | {source for _,a,b,_ in retained for source in (a,b)}
    used = []
    for recipe in reversed(layer):
        _,a,b,value=recipe
        if value in demand:
            used.append(recipe)
            demand.update((a,b))
    position = original_rank.copy()
    for _,a,b,value in reversed(retained):
        for source in (a,b):
            position[source] = min(position.get(source, position[value]), position[value])
    for _,a,b,value in used:
        if value not in position:
            position[value] = len(original)
        for source in (a,b):
            position[source] = min(position.get(source, position[value]), position[value])
    graph = {recipe[3]: recipe for recipe in sorted(used+retained,
             key=lambda row: position.get(row[3], len(original)))}
    for attempt in range(40):
        program = emit(puzzle,graph,randomizer,attempt)
        if program is not None:
            replay(puzzle,program)
            return program
    return None


def reachable_recipes(starts, recipes, selected):
    built = set(starts)
    open_recipes = {value: recipes[value] for value in selected}
    order = []
    while open_recipes:
        added = []
        for value, options in open_recipes.items():
            found = next((r for r in options if r[1] in built and r[2] in built), None)
            if found:
                built.add(value)
                order.append(found)
                added.append(value)
        if not added:
            break
        for value in added:
            open_recipes.pop(value)
    return order, set(open_recipes)


def close_support_cycle(z3, solver, recipes, flags, unreachable, need):
    escapes = set()
    for value in unreachable:
        for _, a, b, _ in recipes[value]:
            if a not in unreachable and b not in unreachable:
                escapes.add((value, min(a,b), max(a,b)))
    external = [z3.And(flags[v], *(flags[x] for x in {a,b} if x in flags))
                for v,a,b in sorted(escapes)]
    root = z3.Or(*(flags[v] for v in unreachable))
    if not external:
        solver.add(z3.Not(root))
    elif unreachable & need:
        solver.add(z3.Or(*external))
    else:
        solver.add(z3.Implies(root, z3.Or(*external)))


def dependency_components(recipes, selected, unreachable, starts):
    """Find unsupported sink components in the selected arithmetic dependency graph."""
    available = selected | starts
    adjacent = {v: set() for v in unreachable}
    reverse = {v: set() for v in unreachable}
    for value in unreachable:
        for _, a, b, _ in recipes[value]:
            if a in available and b in available:
                for operand in (a, b):
                    if operand in unreachable:
                        adjacent[value].add(operand)
                        reverse[operand].add(value)

    visited = set()
    order = []
    for v in adjacent:
        if v in visited:
            continue
        stack = [(v, False)]
        while stack:
            node, finished = stack.pop()
            if finished:
                order.append(node)
            elif node not in visited:
                visited.add(node)
                stack.append((node, True))
                stack.extend((parent, False) for parent in adjacent[node] if parent not in visited)
    remaining = set(unreachable)
    sinks = []
    for v in reversed(order):
        if v not in remaining:
            continue
        component = {v}
        remaining.remove(v)
        pending = [v]
        while pending:
            node = pending.pop()
            for child in reverse[node] & remaining:
                remaining.remove(child)
                component.add(child)
                pending.append(child)
        if all(adjacent[node] <= component for node in component):
            sinks.append(component)
    return sinks


def solve(case):
    import z3

    key,puzzle,original,candidates,milliseconds,lazy,minimum_novel,extra_width,components,scaling=case
    randomizer=random.Random(key)
    best=None
    incumbent={r[3] for r in original}
    starts=set(puzzle.starts)
    for cap,removed,retained,need,donor_values in candidates:
        pool=deduce_candidates(puzzle,removed,need,donor_values,cap,extra_width)
        if scaling:
            pool=sorted(set(pool)|scaled_skeleton(puzzle,removed,need,170))
        # Retained producers are intentionally outside the layer. Each value
        # must have one producer when the two complete subgraphs are joined.
        blocked={r[3] for r in retained}
        pool=[value for value in pool if value not in blocked]
        recipes,depth=recipe_graph(pool,starts,cap)
        if not need <= recipes.keys():
            continue
        slack=len(removed)-len(need)
        if slack < 2:
            continue
        solver=z3.Solver()
        solver.set(timeout=milliseconds)
        rank_bits=len(removed).bit_length()
        rank={value:z3.BitVec(f"r{value}",rank_bits) for value in recipes}
        rank.update({s:z3.BitVecVal(0,rank_bits) for s in starts})
        active={value:z3.Bool(f"v{value}") for value in recipes}
        for v,expressions in recipes.items():
            clauses=[]
            for _,a,b,_ in expressions:
                inputs = [active[x] for x in {a,b} if x not in starts]
                if not lazy:
                    inputs.extend((z3.ULT(rank[a],rank[v]),z3.ULT(rank[b],rank[v])))
                clauses.append(z3.And(*inputs))
            support = z3.Or(*clauses)
            if not lazy:
                support = z3.And(z3.UGE(rank[v],depth[v]),support)
            solver.add(z3.Implies(active[v],support))
        solver.add(*(active[v] for v in need))
        novel=[(flag,1) for value,flag in active.items() if value not in incumbent]
        if len(novel)<minimum_novel:
            continue
        if minimum_novel:
            solver.add(z3.PbGe(novel,minimum_novel))
        optional=[(flag,1) for value,flag in active.items() if value not in need]
        bound=slack-1
        if best is not None:
            bound-=len(original)-len(best)
        if bound<0 or not optional:
            continue
        solver.add(z3.PbLe(optional,bound))
        deadline = time.monotonic() + (2.7 if components else 30)
        for _ in range(65 if lazy else 2):
            if time.monotonic() >= deadline:
                break
            if solver.check()!=z3.sat:
                break
            model=solver.model()
            selected={value for value,v in active.items() if z3.is_true(model.eval(v))}
            layer,unreachable=reachable_recipes(starts, recipes, selected)
            if unreachable & need:
                close_support_cycle(z3,solver,recipes,active,unreachable,need)
                if components:
                    for group in dependency_components(recipes, selected, unreachable, starts)[:16]:
                        if group != unreachable:
                            close_support_cycle(z3,solver,recipes,active,group,need)
                continue
            program=compile_candidate(puzzle,original,retained,layer,randomizer)
            novel_values = set(replay(puzzle,program,keep_values=True)) - incumbent - starts if program else set()
            if program and len(novel_values) >= minimum_novel and len(program)<(len(best) if best else len(original)):
                best=program
                bound=len(program)-len(retained)-len(need)-1
                if bound<0:
                    break
                solver.add(z3.PbLe(optional,bound))
            else:
                solver.add(z3.Or(*(z3.Not(active[value]) for value in selected if value not in need)))
    return key,best


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("puzzles",type=Path)
    parser.add_argument("baseline",type=Path)
    parser.add_argument("--bank",type=Path,action="append",default=[])
    parser.add_argument("--sample",type=int,default=140)
    parser.add_argument("--workers",type=int,default=6)
    parser.add_argument("--milliseconds",type=int,default=2200)
    parser.add_argument("--lazy",action="store_true",
                        help="prove reachability through iterative support cuts")
    parser.add_argument("--whole-graph",action="store_true",
                        help="synthesize the entire arithmetic graph from the candidate universe")
    parser.add_argument("--minimum-novel",type=int,default=3)
    parser.add_argument("--component-cuts",action="store_true",
                        help="require unsupported arithmetic components to have an external derivation")
    parser.add_argument("--scale-skeleton",action="store_true",
                        help="add candidates from global scale and translation changes")
    parser.add_argument("-o","--output",type=Path,required=True)
    args=parser.parse_args()
    if args.scale_skeleton and not args.whole_graph:
        parser.error("--scale-skeleton requires --whole-graph")
    puzzles=load_puzzles(args.puzzles)
    baseline=load_programs(args.baseline,puzzles)
    best={key:rows[0][0] for key,rows in baseline.items()}
    extra=defaultdict(Counter)
    for path in args.bank:
        for key,rows in load_programs(path,puzzles,multiple=True).items():
            for _,values,_ in rows:
                extra[key].update(set(values))
    selected=[]
    for key,rows in baseline.items():
        p=puzzles[key]
        program,values,_=rows[0]
        original=value_recipes(p,program,values)
        if args.whole_graph:
            outputs=set(p.targets)-set(p.starts)
            alternate_count=len(extra[key].keys()-set(values))
            if 18 <= len(original) <= 160 and alternate_count >= 15:
                priority=(len(original)-len(outputs))/len(original) + min(100,alternate_count)/100
                selected.append((priority,key,p,original,[(p.limit,original,[],outputs,extra[key])]))
            continue
        candidates=[]
        prior_size=None
        for cap in (96,256,640,2048,8192,32768,131072,524288,2097152,8388608,33554432):
            if cap>p.limit:
                break
            removed,retained,need=cut(p,original,cap)
            slack=len(removed)-len(need)
            if len(removed)==prior_size: continue
            prior_size=len(removed)
            if 7<=len(removed)<=58 and slack>=4 and len(need)>=3:
                candidates.append((slack/(len(removed)**0.40), cap,removed,retained,need,extra[key]))
        if candidates:
            candidates.sort(reverse=True,key=lambda row:row[0])
            selected.append((candidates[0][0],key,p,original,[r[1:] for r in candidates[:2]]))
    selected.sort(reverse=True,key=lambda row:row[0])
    cases=[(*r[1:],args.milliseconds,args.lazy,args.minimum_novel,
            (110 if args.scale_skeleton else 230 if args.component_cuts else 155)
            if args.whole_graph else 110, args.component_cuts,args.scale_skeleton)
           for r in selected[:args.sample or None]]
    with ProcessPoolExecutor(max_workers=args.workers) as workers:
        for i,(key,program) in enumerate(workers.map(solve,cases),1):
            if program and len(program)<len(best[key]):
                values=replay(puzzles[key],program,keep_values=True)
                novelty=len(set(values)-set(baseline[key][0][1]))
                if novelty>=args.minimum_novel:
                    print(key,len(best[key]),"->",len(program),"novel",novelty,flush=True)
                    best[key]=program
            if i%20==0 or i==len(cases):
                print(f"{i}/{len(cases)} layers searched; score {sum(map(len,best.values())):,}",flush=True)
    write_submission(args.output,best)
    load_programs(args.output,puzzles)


if __name__=="__main__":
    main()
