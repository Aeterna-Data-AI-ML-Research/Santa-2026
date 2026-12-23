"""Search for cheaper producers of internal values shared by several targets."""

import argparse
from collections import Counter
import csv
import ctypes
from dataclasses import dataclass
import json
from pathlib import Path
import random
import subprocess
import time

from benchmark import ElfVM, Puzzle, read_puzzles
from macro_strategy import emit_graph
from portfolio import verify_portfolio
from six_target_rebuild import numeric_trace, read_program_rows


@dataclass
class Cut:
    root: int
    removed: set
    kept: tuple
    reach: int


def within_inventory(puzzle, graph):
    recipes = {value: [] for value in graph}
    values = sorted(graph.keys() | set(puzzle.starts))
    for i, left in enumerate(values):
        for right in values[:i + 1]:
            for recipe in binary(left, right, puzzle.limit):
                if recipe[3] in recipes and recipe[3] not in recipe[1:3]:
                    recipes[recipe[3]].append(recipe)
    return recipes


def recover_context(cut, inventory):
    """Recover old values with alternate producers that do not depend on the cut."""
    available = set(cut.kept)
    possible = inventory.keys() - cut.removed - available
    recovered = {}
    while possible:
        found = set()
        for value in sorted(possible):
            for recipe in inventory[value]:
                if recipe[1] in available and recipe[2] in available:
                    recovered[value] = recipe
                    found.add(value)
                    break
        if not found:
            break
        available.update(found)
        possible -= found
    return Cut(cut.root, cut.removed, tuple(sorted(available)), cut.reach), recovered


def context_for_plan(plan, recovered):
    required = {parent for recipe in plan.values() for parent in recipe[1:3]} & recovered.keys()
    needed = {}
    queue = sorted(required)
    for value in queue:
        if value in needed:
            continue
        recipe = recovered[value]
        needed[value] = recipe
        queue.extend(parent for parent in recipe[1:3] if parent in recovered)
    return needed


def helper_cuts(puzzle, graph, minimum_cut, minimum_reach):
    """Delete each producer with the ancestors that have no surviving consumer."""
    starts = set(puzzle.starts)
    targets = set(puzzle.targets)
    users = {value: set() for value in graph}
    for value, (_, left, right, _) in graph.items():
        for parent in {left, right} - starts:
            users[parent].add(value)
    masks = {v: 1 << bit for bit, v in enumerate(sorted(targets)) if v in graph}
    for value in reversed(graph):
        masks[value] = masks.get(value, 0) | sum_target_masks(users[value], masks)
    cuts = []
    for root in graph:
        reach = masks[root].bit_count()
        if root in targets or reach < minimum_reach:
            continue
        removed = {root}
        queue = [root]
        for value in queue:
            for parent in set(graph[value][1:3]) - starts - targets - removed:
                if users[parent] <= removed:
                    removed.add(parent)
                    queue.append(parent)
        if len(removed) < minimum_cut:
            continue
        dependent = {root}
        queue = [root]
        for value in queue:
            found = users[value] - dependent
            dependent.update(found)
            queue.extend(found)
        kept = tuple(sorted(starts | (graph.keys() - removed - dependent)))
        cuts.append(Cut(root, removed, kept, reach))
    return sorted(cuts, key=lambda c: (-len(c.removed), -c.reach, c.root))


def sum_target_masks(children, masks):
    bits = 0
    for child in children:
        bits |= masks[child]
    return bits


def restore_private_anchor(cut, graph, minimum_cut):
    """Try retaining one branch of a private cone when it can seed a new producer."""
    options = []
    for value in sorted(cut.removed - {cut.root}):
        kept_branch = {value}
        pending = [value]
        for node in pending:
            parents = (set(graph[node][1:3]) & cut.removed) - kept_branch
            kept_branch.update(parents)
            pending.extend(parents)
        if len(cut.removed) - len(kept_branch) >= minimum_cut:
            options.append((len(kept_branch), value.bit_length(), value, kept_branch))
    if not options:
        return None
    _, _, _, kept_branch = max(options)
    return Cut(cut.root, cut.removed - kept_branch, tuple(sorted(set(cut.kept) | kept_branch)), cut.reach)


def binary(left, right, limit):
    """Four operations, in the same index order as the GPU pair generator."""
    high, low = max(left, right), min(left, right)
    return (("+", high, low, high + low if high + low <= limit else 0),
            ("-", high, low, high - low),
            ("*", high, low, high * low if low > 1 and high * low <= limit else 0),
            ("/", high, low, high // low if low > 1 and high % low == 0 else 0))


def complements(target, anchor, limit):
    return (target - anchor if target > anchor else 0,
            anchor - target if anchor > target else 0,
            target + anchor if target + anchor <= limit else 0,
            target // anchor if anchor > 1 and target % anchor == 0 else 0,
            anchor // target if target < anchor and anchor % target == 0 else 0,
            target * anchor if target * anchor <= limit else 0)


def input_catalogue(cut, limit, cap, seed):
    roots = set(cut.kept)
    one = {}
    for i, left in enumerate(cut.kept):
        for right in cut.kept[:i + 1]:
            for recipe in binary(left, right, limit):
                value = recipe[3]
                if value and value != cut.root and value not in roots:
                    one.setdefault(value, recipe)
    values = sorted(one)
    if len(values) > cap:
        values = sorted(random.Random(seed).sample(values, cap))
    return values, {v: one[v] for v in values}


def search_metadata(cut, one, limit, capacity):
    pairs = (len(cut.kept) + 1) * len(one)
    slots = 1 << max(8, (3 * pairs + len(cut.kept) + len(one) - 1).bit_length())
    return cut.root, limit, len(cut.kept), len(one), slots - 1, capacity, 80


class MetalSearch:
    name = "Metal"

    def __init__(self, library, source):
        self.library = ctypes.CDLL(str(library))
        self.library.shared_helper_error.restype = ctypes.c_char_p
        self.library.shared_helper_initialize.argtypes = [ctypes.c_char_p]
        self.library.shared_helper_search.argtypes = [ctypes.POINTER(ctypes.c_uint64)] * 3 + [
            ctypes.POINTER(ctypes.c_uint32)] * 2
        self.check(self.library.shared_helper_initialize(source.encode()))

    def check(self, status):
        if status:
            raise RuntimeError(self.library.shared_helper_error().decode())

    def search(self, cut, one, limit, capacity):
        meta = search_metadata(cut, one, limit, capacity)
        roots = (ctypes.c_uint64 * len(cut.kept))(*cut.kept)
        second = (ctypes.c_uint64 * len(one))(*one)
        params = (ctypes.c_uint64 * len(meta))(*meta)
        result = (ctypes.c_uint32 * (capacity * 7))()
        counters = (ctypes.c_uint32 * 2)()
        self.check(self.library.shared_helper_search(roots, second, params, result, counters))
        rows = [tuple(result[i:i + 7]) for i in range(0, min(capacity, counters[0]) * 7, 7)]
        return rows, tuple(counters)


class CudaSearch:
    name = "CUDA"

    def __init__(self, source):
        import cupy as cp

        self.cp = cp
        module = cp.RawModule(code=source, options=("--std=c++17",))
        self.kernels = [module.get_function(name) for name in ("fill_index", "find_splits", "find_horner")]

    def search(self, cut, one, limit, capacity):
        cp = self.cp
        meta = search_metadata(cut, one, limit, capacity)
        roots, second, params = (cp.asarray(values, dtype=cp.uint64) for values in (cut.kept, one, meta))
        table = cp.zeros(meta[4] + 1, dtype=cp.uint32)
        result = cp.empty((capacity, 7), dtype=cp.uint32)
        counters = cp.zeros(2, dtype=cp.uint32)
        sizes = (4 * (len(cut.kept) + 1) * len(one) + len(cut.kept) + len(one),
                 meta[4] + 1, len(cut.kept) ** 2 * 36)
        for kernel, count in zip(self.kernels, sizes, strict=True):
            kernel(((count + 255) // 256,), (256,), (roots, second, params, table, result, counters))
        counts = tuple(map(int, counters.get()))
        return result[:min(capacity, counts[0])].get().tolist(), counts


class ReferenceSearch:
    name = "CPU reference"

    def search(self, cut, one, limit, capacity):
        roots = cut.kept
        stride = len(roots) + 1
        pairs = len(one) * stride * 4
        lookup = {value: pairs + 1 + i for i, value in enumerate((*roots, *one))}
        for i, value in enumerate(one):
            for j, root in enumerate((*roots, value)):
                for op, recipe in enumerate(binary(value, root, limit)):
                    if recipe[3] and recipe[3] != cut.root:
                        lookup.setdefault(recipe[3], 4 * (i * stride + j) + op + 1)
        rows = []
        for left, code in lookup.items():
            for mode, right in enumerate(complements(cut.root, left, limit)):
                if right in lookup and (mode not in (0, 3) or right >= left):
                    rows.append((0, code, lookup[right], mode, 0, 0, 0))
        for i, left in enumerate(roots):
            for outer, middle in enumerate(complements(cut.root, left, limit)):
                if not middle or middle == cut.root:
                    continue
                for j, right in enumerate(roots):
                    for inner, deep in enumerate(complements(middle, right, limit)):
                        if deep in lookup and deep not in (middle, cut.root):
                            rows.append((1, lookup[deep], 0, outer, i, j, inner))
        return rows[:capacity], (len(rows), 0)


def recipe_from_complement(mode, anchor, value, result):
    op = "+--*//"[mode]
    if mode in (2, 5):
        anchor, value = value, anchor
    return op, anchor, value, result


def candidate_plan(row, cut, one, catalogue, limit):
    shape, left_code, right_code, outer, i, j, inner = row
    roots = cut.kept
    stable = set(roots)
    plan = {}
    stride = len(roots) + 1
    end = 4 * stride * len(one)

    def decode(code):
        index = code - 1
        if index >= end + len(roots):
            value = one[index - end - len(roots)]
            plan[value] = catalogue[value]
            return value
        if index >= end:
            return roots[index - end]
        a = one[(index // 4) // stride]
        j = (index // 4) % stride
        b = roots[j] if j < len(roots) else a
        recipe = binary(a, b, limit)[index % 4]
        value = recipe[3]
        if value not in stable and value not in plan:
            if value in catalogue:
                plan[value] = catalogue[value]
            else:
                plan.setdefault(a, catalogue[a])
                plan[value] = recipe
        return value

    left = decode(left_code)
    if shape == 0:
        right = decode(right_code)
        if complements(cut.root, left, limit)[outer] != right:
            raise ValueError("GPU split failed exact complement replay")
        plan[cut.root] = recipe_from_complement(outer, left, right, cut.root)
    else:
        middle = complements(cut.root, roots[i], limit)[outer]
        if complements(middle, roots[j], limit)[inner] != left:
            raise ValueError("GPU Horner chain failed exact complement replay")
        if middle not in stable:
            plan[middle] = catalogue.get(middle, recipe_from_complement(inner, roots[j], left, middle))
        plan[cut.root] = recipe_from_complement(outer, roots[i], middle, cut.root)
    return plan


def closure(puzzle, recipes, goals=None):
    """Resolve only the recipes used by a target and give each value one producer."""
    order = {}
    uses = set()
    starts = set(puzzle.starts)

    def visit(value):
        if value in starts or value in order:
            return True
        if value not in recipes or value in uses:
            return False
        uses.add(value)
        recipe = recipes[value]
        if not visit(recipe[1]) or not visit(recipe[2]):
            return False
        uses.remove(value)
        order[value] = recipe
        return True

    return order if all(visit(t) for t in (goals if goals is not None else puzzle.targets)) else None


def ordered_schedule(puzzle, graph, original):
    """Keep the incumbent order where dependencies permit it, inserting helpers on demand."""
    targets = (*[v for v in original if v in graph], *puzzle.targets)
    ordered = closure(puzzle, graph, targets)
    if ordered is None:
        return None
    remaining = Counter(v for _, a, b, _ in ordered.values() for v in (a, b))
    registers = {v: i for i, v in enumerate(puzzle.starts) if remaining[v]}
    free = sorted(set(range(puzzle.registers)) - set(registers.values()), reverse=True)
    program = []
    for op, a, b, value in ordered.values():
        li, ri = registers[a], registers[b]
        for parent in (a, b):
            remaining[parent] -= 1
            if not remaining[parent]:
                free.append(registers.pop(parent))
        if not free:
            return None
        program.append([op, li, ri, free[-1]])
        if remaining[value]:
            registers[value] = free.pop()
    return program


def reconcile_reuse(puzzle, recipes, graph, new_values, budget):
    """Try alternate downstream producers that consume an intermediate from the repair."""
    if not new_values or not budget:
        return graph
    starts = set(puzzle.starts)
    alternatives = set()
    for new in new_values:
        for other in sorted(graph.keys() | starts):
            for recipe in binary(new, other, puzzle.limit):
                _, left, right, out = recipe
                if out in graph and out not in (left, right) and recipe != graph[out]:
                    alternatives.add(recipe)
    users = Counter(parent for _, a, b, _ in graph.values() for parent in (a, b))
    choices = sorted(alternatives, key=lambda r: (
        sum(users[parent] for parent in set(graph[r[3]][1:3]) if parent not in starts), r))[:budget]
    current = dict(recipes)
    neutral = []
    for recipe in choices:
        value = recipe[3]
        if value not in graph:
            continue
        candidate = closure(puzzle, current | {value: recipe})
        if candidate is not None and len(candidate) < len(graph):
            graph = candidate
            current[value] = recipe
        elif candidate is not None and len(candidate) <= len(graph) + 1:
            neutral.append(recipe)
    for i, first in enumerate(neutral[:12]):
        for second in neutral[i + 1:]:
            shared = set(first[1:3]) & set(second[1:3]) & new_values
            if first[3] == second[3] or not shared:
                continue
            changes = {first[3]: first, second[3]: second}
            candidate = closure(puzzle, current | changes)
            if candidate is not None and len(candidate) < len(graph):
                graph = candidate
                current.update(changes)
    return graph


def search_case(puzzle, program, backend, settings):
    ElfVM.verify(puzzle, program)
    trace, _ = numeric_trace(puzzle, program)
    initial = {}
    for recipe in trace:
        if recipe[3] not in puzzle.starts:
            initial.setdefault(recipe[3], recipe)
    incumbent = closure(puzzle, initial)
    if incumbent is None:
        raise ValueError(f"{puzzle.id}: incumbent graph has unresolved dependencies")
    incumbent = {v: recipe for v, recipe in initial.items() if v in incumbent}
    original = frozenset(incumbent)
    visited = {original}
    counters, changes = Counter(), []
    seed = settings["seed"] + sum((i + 1) * ord(c) for i, c in enumerate(puzzle.id))
    best_program = program
    for repeat in range(settings["rounds"]):
        cuts = helper_cuts(puzzle, incumbent, settings["minimum_cut"], settings["minimum_reach"])
        counters["eligible_cuts"] += len(cuts)
        if not cuts:
            break
        inventory = within_inventory(puzzle, incumbent) if settings["alternate_context"] else None
        candidates = []
        trials = cuts[:settings["cuts"]]
        if settings.get("retain_private"):
            trials = [variant for cut in trials
                      for variant in (cut, restore_private_anchor(cut, incumbent, settings["minimum_cut"]))
                      if variant is not None]
        tested_sets = Counter()
        for cut in trials:
            recovered = {}
            if inventory is not None:
                cut, recovered = recover_context(cut, inventory)
                counters["alternate_retained_values"] += len(recovered)
            one, catalogue = input_catalogue(cut, puzzle.limit, settings["one_cap"], seed + repeat + cut.root)
            if not one:
                continue
            matches, (reported, dropped) = backend.search(cut, one, puzzle.limit, settings["match_cap"])
            counters["searched_cuts"] += 1
            counters["depth_two_pairs"] += (len(cut.kept) + 1) * len(one)
            counters["index_probe_overruns"] += dropped
            counters["reported_matches"] += reported
            counters["matches_outside_cap"] += max(0, reported - len(matches))
            builds = []
            signatures = set()
            for row in matches:
                plan = candidate_plan(row, cut, one, catalogue, puzzle.limit)
                signature = tuple(sorted(plan.values()))
                if len(plan) <= len(cut.removed) + settings.get("raw_slack", settings["slack"]) and signature not in signatures:
                    signatures.add(signature)
                    novel = len(plan.keys() - incumbent.keys())
                    if novel:
                        builds.append((len(plan), -novel, signature, row[0], plan))
            stable = {v: recipe for v, recipe in incumbent.items() if v not in cut.removed}
            for _, _, _, shape, plan in sorted(builds, key=lambda item: item[:3])[:settings["plans"]]:
                recipes = stable | context_for_plan(plan, recovered) | plan
                graph = closure(puzzle, recipes)
                counters["structural_plans"] += 1
                if graph is None:
                    continue
                graph = reconcile_reuse(puzzle, recipes, graph, plan.keys() - incumbent.keys(), settings["reconcile"])
                new = len(graph.keys() - incumbent.keys())
                if not new or len(graph) > len(best_program) + settings["slack"]:
                    continue
                signature = frozenset(graph)
                if signature in visited or tested_sets[signature] >= 3:
                    continue
                tested_sets[signature] += 1
                novel = len(signature - original)
                removed = len(original - signature)
                publishable = (len(graph) < len(best_program) and novel >= settings["minimum_novel"]
                               and removed >= settings["minimum_removed"])
                if publishable:
                    counters["shorter_graphs"] += 1
                elif not settings["walk"] or repeat + 1 == settings["rounds"]:
                    continue
                note = {"root": cut.root, "private_cut": len(cut.removed), "target_reach": cut.reach,
                        "new_values": novel, "removed_values": removed,
                        "shape": "split" if shape == 0 else "Horner", "length": len(graph)}
                candidates.append(((not publishable, len(graph), -novel), graph, note))
        for rank, graph, note in sorted(candidates, key=lambda item: item[0])[:settings["plans"]]:
            new_program = ordered_schedule(puzzle, graph, incumbent)
            if new_program is None:
                new_program = emit_graph(puzzle, graph, random.Random(seed + len(graph)))
            if new_program is None:
                counters["allocation_failures"] += 1
                continue
            note["peak"] = ElfVM.verify(puzzle, new_program)
            if not rank[0]:
                best_program = new_program
                changes.append(note)
            else:
                counters["walk_steps"] += 1
            trace, _ = numeric_trace(puzzle, new_program)
            incumbent = {recipe[3]: recipe for recipe in trace}
            visited.add(frozenset(incumbent))
            break
        else:
            break
    return {"id": puzzle.id, "instructions": len(program), "savings": len(program) - len(best_program),
            "stats": dict(counters), "changes": changes, "program": best_program if changes else None}


def default_settings():
    return dict(seed=20261214, minimum_cut=3, minimum_reach=2, minimum_novel=2,
                minimum_removed=5, cuts=4, rounds=3, one_cap=10000,
                match_cap=8192, plans=64, slack=1, reconcile=36, walk=1, alternate_context=0,
                raw_slack=2, retain_private=0)


def shared_helper_control(backend):
    """Exercise the complete GPU-to-register path with a shared private cone."""
    puzzle = Puzzle("shared_helper_control", (2, 3, 5, 7, 11, 13), (63, 64, 66, 68), 10000, 48)
    program = [["+", 1, 1, 6], ["+", 4, 6, 7], ["+", 3, 2, 8], ["+", 7, 8, 9],
               ["+", 9, 8, 10], ["+", 5, 3, 11], ["+", 10, 11, 12],
               ["+", 12, 0, 13], ["+", 12, 1, 14], ["+", 12, 2, 15], ["+", 12, 3, 16]]
    settings = default_settings() | {"minimum_reach": 4, "minimum_cut": 5, "one_cap": 150, "rounds": 1}
    result = search_case(puzzle, program, backend, settings)
    if not result["savings"]:
        raise ValueError("The shared helper control did not shorten")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("puzzles", type=Path)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--backend", choices=("metal", "cuda", "reference"), default="metal")
    parser.add_argument("--ids", nargs="+")
    parser.add_argument("--sample", type=int)
    parser.add_argument("--donor", type=Path)
    for key, value in default_settings().items():
        parser.add_argument("--" + key.replace("_", "-"), type=int, default=value)
    args = parser.parse_args()
    settings = {key: getattr(args, key) for key in default_settings()}
    files = Path(__file__).resolve().parent
    source = (files / "shared_helper_gpu.kernels").read_text()
    args.output.mkdir(exist_ok=True, parents=True)
    if args.backend == "metal":
        library = args.output / "shared_helper.dylib"
        subprocess.run(["clang++", "-std=c++17", "-O3", "-fobjc-arc", "-dynamiclib",
                        "-framework", "Foundation", "-framework", "Metal",
                        str(files / "shared_helper_metal.mm"), "-o", str(library)], check=True)
        backend = MetalSearch(library, source)
    elif args.backend == "cuda":
        backend = CudaSearch(source)
    else:
        backend = ReferenceSearch()
    portfolio = dict(read_program_rows(args.baseline))
    baseline = sum(map(len, portfolio.values()))
    verify_portfolio(args.puzzles, args.baseline.read_bytes(), baseline)
    selected = args.ids or list(portfolio)
    if args.sample:
        selected = sorted(random.Random(settings["seed"]).sample(selected, args.sample))
    puzzles = read_puzzles(args.puzzles, selected)
    seeds = {}
    if args.donor:
        with args.donor.open(newline="") as file:
            csv.field_size_limit(131_072)
            for row in csv.DictReader(file):
                key = row["id"]
                if key not in puzzles:
                    continue
                candidate = json.loads(row["program"])
                if not len(portfolio[key]) <= len(candidate) <= len(portfolio[key]) + 2:
                    continue
                puzzle = puzzles[key]
                ElfVM.verify(puzzle, candidate)
                old = {r[3] for r in numeric_trace(puzzle, portfolio[key])[0]}
                changed = len({r[3] for r in numeric_trace(puzzle, candidate)[0]} - old)
                if changed >= 12 and (key not in seeds or changed > seeds[key][0]):
                    seeds[key] = changed, row.get("source", args.donor.name), candidate
        selected = [key for key in selected if key in seeds]
    start = time.monotonic()
    results, stats = [], Counter()
    for index, key in enumerate(selected, 1):
        incumbent = portfolio[key]
        selected_seed = seeds[key][2] if args.donor else incumbent
        result = search_case(puzzles[key], selected_seed, backend, settings)
        if args.donor:
            result["seed_source"] = seeds[key][1]
            result["seed_new_values"] = seeds[key][0]
            result["seed_savings"] = result["savings"]
            if result["program"] and len(result["program"]) < len(incumbent):
                result["savings"] = len(incumbent) - len(result["program"])
            else:
                result["program"] = None
                result["savings"] = 0
        results.append(result)
        stats.update(result["stats"])
        if result["savings"]:
            portfolio[key] = result["program"]
        if result["savings"] or index % 20 == 0 or index == len(selected):
            print(f"{index}/{len(selected)} {key} savings={result['savings']} "
                  f"seconds={time.monotonic() - start:.1f} {dict(stats)}", flush=True)
    saved = sum(row["savings"] for row in results)
    out = args.output / "submission.csv"
    if saved:
        with out.open("w", newline="") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(("id", "program"))
            writer.writerows((key, json.dumps(p, separators=(",", ":"))) for key, p in portfolio.items())
    else:
        out.write_bytes(args.baseline.read_bytes())
    verify_portfolio(args.puzzles, out.read_bytes(), baseline - saved)
    (args.output / "evidence.json").write_text(json.dumps({"backend": backend.name, "baseline": baseline,
        "score": baseline - saved, "seconds": time.monotonic() - start, "settings": settings,
        "metrics": dict(stats), "rows": results}, indent=2) + "\n")
    print(f"Verified {baseline - saved:,} instructions across all 1,000 programs", flush=True)


if __name__ == "__main__":
    main()
