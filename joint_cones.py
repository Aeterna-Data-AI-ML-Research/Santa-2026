"""Choose complete target constructions jointly across multiple arithmetic programs."""
import argparse
from collections import Counter, defaultdict, deque
from concurrent.futures import ProcessPoolExecutor
from math import exp
from pathlib import Path
import random

from optimize import load_programs, load_puzzles, replay, write_submission
from regrow import value_recipes

STATE = None


def get_support(puzzle, recipes):
    support = {}
    for op, left, right, value in recipes:
        support[value] = support.get(left, frozenset()) | support.get(right, frozenset()) | {value}
    return {target: support.get(target, frozenset()) for target in puzzle.targets}


def choose_recipes(puzzle, included, parents, randomizer):
    pending = defaultdict(list)
    for parent in parents:
        for recipe in parent:
            op, left, right, value = recipe
            if {left, right, value} <= included:
                pending[left].append(recipe)
                if right != left:
                    pending[right].append(recipe)
    built = set(puzzle.starts)
    queue = deque(puzzle.starts)
    chosen = {}
    while queue:
        value = queue.popleft()
        candidates = pending[value]
        randomizer.shuffle(candidates)
        for recipe in candidates:
            _, left, right, result = recipe
            if result not in built and left in built and right in built:
                built.add(result)
                queue.append(result)
                chosen[result] = recipe
    if not puzzle.targets <= built:
        return {}

    demand = set(puzzle.targets)
    for result in reversed(chosen):
        if result in demand:
            _, left, right, _ = chosen[result]
            demand.update((left, right))
    return {result: recipe for result, recipe in chosen.items() if result in demand}


def emit(puzzle, graph, randomizer, attempt):
    remaining = Counter()
    users = defaultdict(list)
    pending = {}
    for value, (_, left, right, _) in graph.items():
        remaining.update((left, right))
        pending[value] = sum(source in graph for source in (left, right))
        users[left].append(value)
        users[right].append(value)

    register = {v: i for i, v in enumerate(puzzle.starts) if remaining[v]}
    free = list(set(range(puzzle.registers)) - set(register.values()))
    ready = [value for value, count in pending.items() if not count]
    order = {value: i for i, value in enumerate(graph)}
    rank = {value: randomizer.random() for value in graph} if attempt else order
    program = []
    while ready:
        def priority(value):
            _, a, b, _ = graph[value]
            if a == b:
                releases = remaining[a] == 2
            else:
                releases = (remaining[a] == 1) + (remaining[b] == 1)
            return (not free and releases == 0, (remaining[value] > 0) - releases, rank[value])

        value = min(ready, key=priority)
        ready.remove(value)
        op, a, b, _ = graph[value]
        ra, rb = register[a], register[b]
        for source in (a, b):
            remaining[source] -= 1
            if not remaining[source]:
                free.append(register.pop(source))
        if not free:
            return None
        program.append([op, ra, rb, free[-1]])
        if remaining[value]:
            register[value] = free.pop()
        for user in users[value]:
            pending[user] -= 1
            if not pending[user]:
                ready.append(user)
    return program if len(program) == len(graph) else None


def init_worker(data):
    global STATE
    STATE = data


def search_cone_assignments(options, first, values, first_mask, randomizer, steps):
    """Swap groups of complete target cones and minimize their arithmetic union."""
    masks = {v: 1 << i for i, v in enumerate(values)}
    if any(v not in masks for v in first_mask):
        return

    def mask(cone):
        return sum(masks[v] for v in cone)

    targets = list(first)
    choices = [[mask(option) for option in options[t]] for t in targets]
    initial = [mask(first[t]) for t in targets]
    genome = initial.copy()
    previous_cost = len(first_mask)
    goal = previous_cost
    indices = list(range(len(targets)))
    for turn in range(steps):
        if turn % 90 == 0:
            genome = initial.copy()
            previous_cost = len(first_mask)
        randomizer.shuffle(indices)
        extent = randomizer.randint(3, max(3, len(indices)))
        blanks = indices[:extent]
        current = 0
        for i in indices[extent:]:
            current |= genome[i]
        proposals = genome.copy()
        for i in blanks:
            options_for_target = choices[i]
            noise = randomizer.randrange(4)
            ranking = [((current | option).bit_count() + randomizer.randrange(noise + 1), option)
                       for option in options_for_target]
            option = min(ranking)[1]
            current |= option
            proposals[i] = option
        cost = current.bit_count()
        heat = 0.3 + 1.2 * (1 - turn % 90 / 90)
        if cost <= previous_cost or randomizer.random() < exp((previous_cost - cost) / heat):
            genome = proposals
            previous_cost = cost
        if cost < goal:
            goal = cost
            yield {v for i, v in enumerate(values) if current & (1 << i)}


def solve(key):
    import z3

    puzzles, baseline, donors, milliseconds, minimum_novel, rollouts = STATE
    puzzle = puzzles[key]
    incumbent, incumbent_values, _ = baseline[key][0]
    parents = [value_recipes(puzzle, incumbent, incumbent_values)]
    signatures = {frozenset(parents[0])}
    for program, values, _ in donors.get(key, []):
        parent = value_recipes(puzzle, program, values)
        signature = frozenset(parent)
        if signature not in signatures:
            parents.append(parent)
            signatures.add(signature)

    if len(parents) < 2:
        return key, None
    starts = set(puzzle.starts)
    options = defaultdict(set)
    for parent in parents:
        for target, cone in get_support(puzzle, parent).items():
            options[target].add(cone)
    # A target's strict supersets can never help the union objective.
    for target, cones in options.items():
        sorted_cones = sorted(cones, key=len)
        minimal = []
        for cone in sorted_cones:
            if not any(other <= cone for other in minimal):
                minimal.append(cone)
        options[target] = minimal
    fixed = set.union(set(), *(set.intersection(*(set(cone) for cone in choices))
                                for choices in options.values()))
    optional = set().union(*(cone for choices in options.values() for cone in choices)) - fixed
    old = set(incumbent_values)
    randomizer = random.Random(key)
    best = None

    def compile_plan(included):
        for variant in range(10):
            graph = choose_recipes(puzzle, included | starts, parents, randomizer)
            if not graph or len(set(graph) - old) < minimum_novel:
                continue
            for attempt in range(10):
                program = emit(puzzle, graph, randomizer, attempt)
                if program is not None:
                    replay(puzzle, program)
                    return program
        return None

    if rollouts and len(puzzle.targets) >= 3:
        first = get_support(puzzle, parents[0])
        first_mask = set().union(*first.values())
        values = sorted(fixed | optional | first_mask)
        for included in search_cone_assignments(options, first, values, first_mask, randomizer, rollouts):
            if len(included - old) < minimum_novel:
                continue
            program = compile_plan(included)
            if program and len(program) < (len(best) if best else len(incumbent)):
                best = program

    variables = {v: z3.Bool(f"v_{v}") for v in sorted(optional)}
    solver = z3.Solver()
    solver.set(timeout=milliseconds)
    for choices in options.values():
        reduced = [sorted(cone - fixed) for cone in choices]
        if all(reduced):
            solver.add(z3.Or(*(z3.And(*(variables[v] for v in cone)) for cone in reduced)))
    novel = [(flag, 1) for v, flag in variables.items() if v not in old]
    needed = minimum_novel - len(fixed - old)
    if needed > len(novel):
        return key, best
    if needed > 0:
        solver.add(z3.PbGe(novel, needed))

    bound = (len(best) if best else len(incumbent)) - len(fixed) - 1
    if bound < 0:
        return key, best
    if not optional:
        return key, compile_plan(fixed) or best
    solver.add(z3.PbLe([(flag, 1) for flag in variables.values()], bound))
    for _ in range(3):
        if solver.check() != z3.sat:
            break
        model = solver.model()
        selected = {v for v, flag in variables.items() if z3.is_true(model.eval(flag))}
        included = starts | fixed | selected
        found = compile_plan(included)
        if found and (best is None or len(found) < len(best)):
            best = found
            new_bound = len(best) - len(fixed) - 1
            if new_bound < 0:
                break
            solver.add(z3.PbLe([(flag, 1) for flag in variables.values()], new_bound))
        else:
            solver.add(z3.Or(*(z3.Not(variables[v]) for v in selected)))
    return key, best


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("puzzles", type=Path)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("--bank", type=Path, action="append", required=True)
    parser.add_argument("--sample", type=int, default=200)
    parser.add_argument("--workers", type=int, default=5)
    parser.add_argument("--milliseconds", type=int, default=2500)
    parser.add_argument("--minimum-novel", type=int, default=4)
    parser.add_argument("--rollouts", type=int, default=0)
    parser.add_argument("-o", "--output", type=Path, required=True)
    args = parser.parse_args()
    puzzles = load_puzzles(args.puzzles)
    baseline = load_programs(args.baseline, puzzles)
    best = {key: rows[0][0] for key, rows in baseline.items()}
    donors = {}
    for path in args.bank:
        for key, rows in load_programs(path, puzzles, multiple=True).items():
            donors.setdefault(key, []).extend(rows)
    order = sorted(puzzles, key=lambda key: (len(donors.get(key, ())), len(best[key])), reverse=True)
    if args.sample:
        order = order[:args.sample]

    dataset = (puzzles, baseline, donors, args.milliseconds, args.minimum_novel, args.rollouts)
    workers = ProcessPoolExecutor(max_workers=args.workers, initializer=init_worker, initargs=(dataset,))
    try:
        for i, (key, program) in enumerate(workers.map(solve, order), 1):
            if program:
                print(key, len(best[key]), "->", len(program), flush=True)
                best[key] = program
            if i % 40 == 0 or i == len(order):
                print(f"{i}/{len(order)} puzzles; score {sum(map(len, best.values())):,}", flush=True)
    finally:
        workers.shutdown()
    write_submission(args.output, best)
    load_programs(args.output, puzzles)


if __name__ == "__main__":
    main()
