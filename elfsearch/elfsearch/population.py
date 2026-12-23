"""Population search with transplant crossover (Step 3).

Each individual is a register-feasible value set (kept in birth order). A child
is made by *transplanting* parent B's construction of a random subset K of
targets into parent A:

    child = A  ∪  cone_B(K)          (B's recipes for K)
    then drop A's private chain for K (values only K used under A's recipes)
    then prune redundant values near the transplant, and run a short local
    search burst before the child competes for a place.

Replacement keeps diversity: a child cannot replace an individual unless it
differs from every member by at least `min_dist` values (Jaccard distance on
the computed values).
"""
from __future__ import annotations

import random
import time
from dataclasses import dataclass

from .bulk import bulk_valueset
from .core import Puzzle
from .schedule import to_program
from .search import LocalSearch
from .valueset import ValueSet


@dataclass
class Individual:
    values: tuple[int, ...]
    cost: int

    @property
    def vset(self) -> frozenset[int]:
        return frozenset(self.values)


def jaccard_distance(a: frozenset, b: frozenset) -> float:
    return 1.0 - len(a & b) / max(1, len(a | b))


def _cone(vs: ValueSet, recipe: dict, roots) -> set[int]:
    out, stack = set(), list(roots)
    while stack:
        v = stack.pop()
        if v in out or v in vs.starts:
            continue
        out.add(v)
        _, a, b = recipe[v]
        stack.append(a)
        stack.append(b)
    return out


def transplant(p: Puzzle, A: Individual, B: Individual, rng: random.Random, frac: float):
    """Return child values (birth-ordered) or None."""
    va = bulk_valueset(p, A.values, order=A.values)
    vb = bulk_valueset(p, B.values, order=B.values)
    targets = [t for t in p.targets if t not in p.start_set]
    K = rng.sample(targets, max(1, int(len(targets) * frac)))
    _, rb, _ = vb.closure()
    _, ra, _ = va.closure()
    gift = _cone(vb, rb, K)
    others_a = _cone(va, ra, [t for t in targets if t not in K])
    private_a = [h for h in _cone(va, ra, K) if h not in others_a and h not in p.targets]
    # birth order: A's prefix, B's transplanted values in B's order, interleaved
    order = list(A.values) + [v for v in B.values if v in gift and v not in va.vals]
    child = bulk_valueset(p, order, order=order)
    rng.shuffle(private_a)
    for h in private_a:
        if child.removable(h):
            child.remove(h)
    gift_new = [v for v in gift if v not in va.vals and v in child.vals]
    rng.shuffle(gift_new)
    for h in gift_new:  # transplanted values made redundant by A's own values
        if h not in p.targets and child.removable(h):
            child.remove(h)
    if not child.is_closed():
        return None
    return tuple(v for v in order if v in child.vals)


def run_population(p: Puzzle, res, t0: float, budget: float, rng: random.Random, seeds,
                   burst: float = 8.0, frac: float = 0.35, min_dist: float = 0.03,
                   mix=(0.0, 0.3, 0.7), temp: float = 0.35):
    """Evolve the given seed value sets until the budget is spent."""
    pop: list[Individual] = []
    for values in seeds:
        ls = LocalSearch(p, values, rng, track_pairs=mix[0] > 0)
        ls.run(res, t0, min(t0 + budget, time.time() + burst), mix, temp)
        pop.append(Individual(ls.feasible_vals, len(set(ls.feasible_vals) - p.start_set)))
    stats = {"children": 0, "replaced": 0, "child_better_than_parents": 0, "failed": 0}
    while time.time() - t0 < budget:
        A, B = (min(rng.sample(pop, 2), key=lambda ind: ind.cost) for _ in range(2))
        if A is B:
            continue
        child_vals = transplant(p, A, B, rng, frac * (0.5 + rng.random()))
        if child_vals is None:
            stats["failed"] += 1
            continue
        ls = LocalSearch(p, child_vals, rng, track_pairs=mix[0] > 0)
        ls.run(res, t0, min(t0 + budget, time.time() + burst), mix, temp)
        if to_program(bulk_valueset(p, ls.feasible_vals, order=ls.feasible_vals), tries=6) is None:
            stats["failed"] += 1  # the transplant never reached a 48-register state
            continue
        child = Individual(ls.feasible_vals, len(set(ls.feasible_vals) - p.start_set))
        stats["children"] += 1
        if child.cost < min(A.cost, B.cost):
            stats["child_better_than_parents"] += 1
        cs = child.vset
        if any(jaccard_distance(cs, ind.vset) < min_dist for ind in pop if ind.cost <= child.cost):
            continue  # duplicate of an equal-or-better member
        worst = max(range(len(pop)), key=lambda i: pop[i].cost)
        if child.cost <= pop[worst].cost:
            pop[worst] = child
            stats["replaced"] += 1
    stats["final_costs"] = sorted(ind.cost for ind in pop)
    return stats
