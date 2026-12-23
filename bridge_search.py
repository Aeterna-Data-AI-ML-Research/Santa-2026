"""Reconstruct whole arithmetic graphs using shared bridges between program lineages."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from heapq import heappop, heappush
from pathlib import Path
import random
import subprocess
import time

import z3

from optimize import load_programs, load_puzzles, replay, write_submission
from rebuild_layer import close_support_cycle, compile_candidate, dependency_components, reachable_recipes
from regrow import value_recipes


@dataclass
class SearchCase:
    key: str
    puzzle: object
    incumbent: tuple
    alternatives: list
    catalog: Path
    width: int
    seconds: float
    minimum_novel: int
    layered: bool
    rollouts: int


def initial_pool(case):
    """Pick distinct near-frontier donors that contribute complementary values."""
    _, incumbent_values, _ = case.incumbent
    pool = set(incumbent_values)
    tight = len(case.incumbent[0])
    options = []
    for program, history, source in case.alternatives:
        margin = len(program) - tight
        values = set(history)
        if 0 <= margin <= max(8, tight // 18) and values != pool:
            options.append((margin, values, source, program, history))
    chosen = []
    for _ in range(min(5, len(options))):
        index = max(range(len(options)), key=lambda i: (
            min(50, len(options[i][1] - pool)) / (2 + options[i][0]),
            len(options[i][1] - pool),
        ))
        _, values, source, program, history = options.pop(index)
        if values <= pool:
            break
        pool.update(values)
        chosen.append((program, history, source))
    return pool, chosen


def recipe_catalog(case, pool):
    puzzle = case.puzzle
    header = (puzzle.limit, len(pool), len(puzzle.targets), case.width)
    inputs = " ".join(map(str, (*header, *sorted(pool), *sorted(puzzle.targets))))
    completed = subprocess.run([str(case.catalog)], input=inputs, check=True,
                               text=True, capture_output=True, timeout=35)
    recipes = defaultdict(list)
    starts = set(puzzle.starts)
    for line in completed.stdout.splitlines():
        op, left, right, output = line.split()
        a, b, v = int(left), int(right), int(output)
        if v not in starts:
            recipes[v].append((op, a, b, v))
    return recipes


def order_recipes(puzzle, recipes, parent, randomizer):
    """Interleave fresh values with a valid anchor order, then orient the graph."""
    starts = set(puzzle.starts)
    pinned = value_recipes(puzzle, parent[0], parent[1])
    anchor_rank = {v: i + 1 for i, (_, _, _, v) in enumerate(pinned)}
    root = {recipe[3]: recipe for recipe in pinned}
    waiting = defaultdict(list)
    missing = []
    ready = []
    queued = set(starts)
    rank = dict.fromkeys(starts, 0)
    for v, options in recipes.items():
        for recipe in (root[v],) if v in root else options:
            a, b = recipe[1:3]
            operands = {a, b} - starts
            for operand in operands:
                waiting[operand].append((len(missing), v))
            if not operands and v not in queued:
                heappush(ready, (anchor_rank.get(v, 0), randomizer.random(), v))
                queued.add(v)
            missing.append(len(operands))
    while ready:
        _, _, v = heappop(ready)
        rank[v] = len(rank)
        for i, output in waiting[v]:
            missing[i] -= 1
            if not missing[i] and output not in queued:
                heappush(ready, (anchor_rank.get(output, 0), randomizer.random(), output))
                queued.add(output)
    return {
        v: [r for r in recipes[v] if rank.get(r[1], rank[v]) < rank[v]
            and rank.get(r[2], rank[v]) < rank[v]]
        for v in sorted(rank.keys() - starts, key=rank.__getitem__)
    }


def reprice_support(puzzle, recipes, parent, old, limit, iterations, minimum_novel, randomizer):
    """Rebuild all target cones, charging shared values once in the selected program."""
    values = [*puzzle.starts, *recipes]
    indices = {v: i for i, v in enumerate(values)}
    bits = [1 << i for i in range(len(values))]
    start_count = len(puzzle.starts)
    targets = [indices[v] for v in sorted(puzzle.targets)]
    old_mask = sum(bits[indices[v]] for v in old if v in indices and v not in puzzle.starts)
    parent_mask = sum(bits[indices[v]] for v in set(parent[1]) - set(puzzle.starts) if v in indices)
    options = [None] * start_count + [
        [(indices[recipe[1]], indices[recipe[2]], recipe) for recipe in rows]
        for rows in recipes.values()
    ]
    incumbent_support = parent_mask
    kept = []
    for attempt in range(iterations):
        if attempt % 16 == 0:
            incumbent_support = parent_mask if attempt % 32 == 0 else old_mask
        bonus = [incumbent_support, old_mask, parent_mask, 0][attempt % 4]
        displaced = randomizer.sample(range(start_count, len(values)), k=(len(recipes) // 6))
        for i in displaced:
            bonus ^= bits[i]
        support = [0] * len(values)
        selected = [None] * len(values)
        slope = randomizer.choice((1, 2, 3, 5, 8))
        reverse = attempt % 2
        for i in range(start_count, len(values)):
            best_cost = float("inf")
            options_i = options[i]
            candidates = reversed(options_i) if reverse else options_i
            for a, b, recipe in candidates:
                shared = support[a] | support[b]
                cost = 8 * (shared & ~bonus).bit_count() + slope * (shared & bonus).bit_count()
                if cost < best_cost:
                    best_cost = cost
                    support[i] = shared | bits[i]
                    selected[i] = recipe
        used = 0
        for j in targets:
            used |= support[j]
        count = used.bit_count()
        if count <= incumbent_support.bit_count() + 3 or attempt % 16 == 1:
            incumbent_support = used
        if count < limit and (used & ~old_mask).bit_count() >= minimum_novel:
            kept.append([selected[i] for i in range(start_count, len(values)) if used & bits[i]])
    return sorted(kept, key=len)


def select_acyclic(case, recipes, parents, old, starts, need, incumbent, initial, stats):
    randomizer = random.Random(case.key)
    original = value_recipes(case.puzzle, incumbent, initial)
    best = None
    best_size = len(incumbent)
    for _, parent in zip(range(4), parents):
        graph_recipes = order_recipes(case.puzzle, recipes, parent, randomizer)
        if case.rollouts:
            for graph in reprice_support(case.puzzle, graph_recipes, parent, old, best_size,
                                         case.rollouts, case.minimum_novel, randomizer):
                stats["rollout_graphs"] += 1
                candidate = compile_candidate(case.puzzle, original, (), graph, randomizer)
                if candidate is not None and len(candidate) < best_size:
                    values = set(replay(case.puzzle, candidate, keep_values=True))
                    novel_count = len(values - old)
                    if novel_count >= case.minimum_novel:
                        best, best_size = candidate, len(candidate)
                        stats["accepted_novel_values"] = novel_count
        if case.seconds <= 0:
            continue
        active = {v: z3.Bool(f"v{v}") for v in graph_recipes}
        novel = [(flag, 1) for v, flag in active.items() if v not in old]
        if len(novel) < case.minimum_novel:
            continue
        optional = [(flag, 1) for v, flag in active.items() if v not in need]
        solver = z3.SolverFor("QF_FD")
        solver.add(*(active[v] for v in need))
        solver.add(z3.PbGe(novel, case.minimum_novel))
        if best_size <= len(need) + case.minimum_novel:
            break
        solver.add(z3.PbLe(optional, best_size - len(need) - 1))
        for v, options in graph_recipes.items():
            parents_by_value = {tuple(sorted({a, b} - starts)) for _, a, b, _ in options}
            if () in parents_by_value:
                continue
            viable = [z3.And(*(active[a] for a in values)) for values in sorted(parents_by_value)
                      if len(values) != 2 or not any((a,) in parents_by_value for a in values)]
            solver.add(z3.Implies(active[v], z3.Or(*viable)))
        deadline = time.monotonic() + case.seconds / min(4, len(parents))
        for _ in range(5):
            remaining = int(1000 * (deadline - time.monotonic()))
            if remaining <= 0:
                break
            solver.set(timeout=remaining)
            status = solver.check()
            stats[str(status)] += 1
            if status != z3.sat:
                break
            model = solver.model()
            chosen = {v for v, flag in active.items() if z3.is_true(model.eval(flag))}
            graph, unreachable = reachable_recipes(starts, graph_recipes, chosen)
            if unreachable:
                raise ValueError(f"{case.key}: ordered graph selected unreachable values")
            stats["reachable_graphs"] += 1
            result = compile_candidate(case.puzzle, original, (), graph, randomizer)
            if result is not None:
                values = set(replay(case.puzzle, result, keep_values=True))
                if len(values - old) >= case.minimum_novel:
                    best = result
                    best_size = len(result)
                    stats["accepted_novel_values"] = len(values - old)
                    if best_size <= len(need) + case.minimum_novel:
                        break
                    solver.add(z3.PbLe(optional, best_size - len(need) - 1))
                    continue
            solver.add(z3.Or(*(z3.Not(active[v]) for v in sorted(chosen - need))))
    return best


def reconstruct(case):
    incumbent, initial, _ = case.incumbent
    puzzle = case.puzzle
    old = set(initial)
    starts = set(puzzle.starts)
    need = set(puzzle.targets) - starts

    pool, donors = initial_pool(case)
    sources = [source for _, _, source in donors]
    recipes = recipe_catalog(case, pool)
    stats = Counter(catalog_values=len(recipes), bridges=len(set(recipes) - pool))
    if len(set(recipes) - old) < case.minimum_novel:
        return case.key, None, stats, sources
    if case.layered:
        best = select_acyclic(case, recipes, [case.incumbent, *donors], old, starts, need,
                              incumbent, initial, stats)
        return case.key, best, stats, sources

    active = {v: z3.Bool(f"v{v}") for v in sorted(recipes)}
    required = [(active[v], 1) for v in sorted(need)]
    optional = [(a, 1) for v, a in active.items() if v not in need]
    novelty = [(a, 1) for v, a in active.items() if v not in old]
    bound = len(incumbent) - len(required) - 1
    if bound < case.minimum_novel:
        return case.key, None, stats, sources

    solver = z3.SolverFor("QF_FD")
    for flag, _ in required:
        solver.add(flag)
    solver.add(z3.PbLe(optional, bound), z3.PbGe(novelty, case.minimum_novel))
    for v, choices in recipes.items():
        parents = {tuple(sorted({a, b} - starts)) for _, a, b, _ in choices}
        parents = {p for p in parents if len(p) != 2 or not any((a,) in parents for a in p)}
        conditions = [z3.And(*(active[a] for a in p)) for p in sorted(parents)]
        if () not in parents:
            solver.add(z3.Implies(active[v], z3.Or(*conditions)))

    # The original graph guides branching. Its size is outside the allowed budget.
    for v, flag in active.items():
        solver.set_initial_value(flag, z3.BoolVal(v in old))
    randomizer = random.Random(case.key)
    original = value_recipes(puzzle, incumbent, initial)
    deadline = time.monotonic() + case.seconds
    best = None
    for _ in range(64):
        remaining = int(1000 * (deadline - time.monotonic()))
        if remaining <= 0:
            break
        solver.set(timeout=remaining)
        status = solver.check()
        stats[str(status)] += 1
        if status != z3.sat:
            break
        model = solver.model()
        selected = {v for v, flag in active.items() if z3.is_true(model.eval(flag))}
        graph, unreachable = reachable_recipes(starts, recipes, selected)
        if unreachable:
            stats["cycle_rejections"] += 1
            close_support_cycle(z3, solver, recipes, active, unreachable, need)
            for component in dependency_components(recipes, selected, unreachable, starts)[:8]:
                if component != unreachable:
                    close_support_cycle(z3, solver, recipes, active, component, need)
        if unreachable & need:
            continue
        stats["reachable_graphs"] += 1
        program = compile_candidate(puzzle, original, (), graph, randomizer)
        if program is None:
            stats["unschedulable_graphs"] += 1
        else:
            values = set(replay(puzzle, program, keep_values=True))
            novel_values = len(values - old)
            if novel_values >= case.minimum_novel:
                best = program
                stats["accepted_novel_values"] = novel_values
                bound = len(program) - len(need) - 1
                if bound < case.minimum_novel:
                    break
                solver.add(z3.PbLe(optional, bound))
                continue
        solver.add(z3.Or(*(z3.Not(active[v]) for v in sorted(selected - need))))
    return case.key, best, stats, sources


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("puzzles", type=Path)
    cli.add_argument("baseline", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--catalog", type=Path, required=True)
    cli.add_argument("--bank", type=Path, action="append", default=[])
    cli.add_argument("--sample", type=int, default=0)
    cli.add_argument("--workers", type=int, default=8)
    cli.add_argument("--seconds", type=float, default=3)
    cli.add_argument("--width", type=int, default=55)
    cli.add_argument("--minimum-novel", type=int, default=12)
    cli.add_argument("--layered", action="store_true",
                     help="orient the recipe graph with feasible complete-program orders")
    cli.add_argument("--rollouts", type=int, default=0,
                     help="reprice the complete target dependency graph this many times per order")
    args = cli.parse_args()
    if args.output.exists():
        cli.error(f"output already exists: {args.output}")
    if args.rollouts and not args.layered:
        cli.error("--rollouts requires --layered")
    puzzles = load_puzzles(args.puzzles)
    baseline = load_programs(args.baseline, puzzles)
    donors = defaultdict(list)
    for path in args.bank:
        for key, candidates in load_programs(path, puzzles, multiple=True).items():
            donors[key].extend(candidates)
    selected = {key: rows[0][0] for key, rows in baseline.items()}
    order = sorted(puzzles, key=lambda key: (len(selected[key]), key))
    if 0 < args.sample < len(order):
        order = [order[len(order) * i // args.sample] for i in range(args.sample)]
    cases = [SearchCase(key, puzzles[key], baseline[key][0], donors[key], args.catalog.resolve(),
                        args.width, args.seconds, args.minimum_novel, args.layered,
                        args.rollouts) for key in order]
    baseline_score = sum(map(len, selected.values()))
    totals = Counter()
    wins = 0
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for number, (key, program, stats, sources) in enumerate(pool.map(reconstruct, cases), 1):
            totals.update(stats)
            if program is not None:
                saving = len(selected[key]) - len(program)
                print(f"{key}: saved {saving} with {stats['accepted_novel_values']} new values. "
                      f"Donor sources: {sources}", flush=True)
                selected[key] = program
                wins += 1
            if number % 20 == 0 or number == len(cases):
                print(f"Completed {number}/{len(cases)}. {dict(totals)}", flush=True)
    write_submission(args.output, selected)
    verified = load_programs(args.output, puzzles)
    score = sum(len(rows[0][0]) for rows in verified.values())
    print(f"Verified {score:,} instructions across {len(verified):,} puzzles. "
          f"Saved {baseline_score - score:,} across {wins} puzzles.")


if __name__ == "__main__":
    main()
