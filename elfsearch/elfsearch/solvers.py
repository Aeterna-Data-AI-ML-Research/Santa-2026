"""Anytime solvers with a common signature: solve(puzzle, budget, seed, **cfg) -> Result.

Every solver returns the best *register-feasible, replay-verified* program it
found, plus a trace of (seconds, best length) for anytime comparisons.
"""
from __future__ import annotations

import random
import time
from dataclasses import dataclass, field

from .construct import greedy_construct
from .core import Puzzle, replay
from .schedule import to_program


@dataclass
class Result:
    best: int | None = None
    program: list | None = None
    trace: list = field(default_factory=list)
    stats: dict = field(default_factory=dict)

    def offer(self, p: Puzzle, program, t0: float) -> bool:
        if program is None:
            return False
        if self.best is None or len(program) < self.best:
            replay(p, program)
            self.best, self.program = len(program), program
            self.trace.append((round(time.time() - t0, 2), self.best))
            return True
        return False


def random_greedy_config(rng: random.Random) -> dict:
    return {"width": rng.choice((8, 16, 24, 32)), "shuffle": rng.choice((0.0, 0.2, 0.5)),
            "pool_cap": rng.choice((10, 14, 20, 26))}


def solve_greedy(p: Puzzle, budget: float, seed: int, **_) -> Result:
    """Step-1 baseline: randomised restarts of the register-aware constructor."""
    rng, res, t0 = random.Random(seed), Result(), time.time()
    n = infeasible = 0
    while time.time() - t0 < budget:
        cfg = random_greedy_config(rng)
        vs = greedy_construct(p, seed=rng.randrange(10**9), **cfg)
        prog = to_program(vs, seed=rng.randrange(10**9))
        n += 1
        infeasible += prog is None
        res.offer(p, prog, t0)
    res.stats = {"constructions": n, "infeasible": infeasible}
    return res


def _seed_state(p: Puzzle, rng: random.Random, res: Result, t0: float, budget: float, frac: float = 0.15):
    """Best register-feasible greedy construction within a share of the budget."""
    best = None
    while time.time() - t0 < budget * frac or best is None:
        vs = greedy_construct(p, seed=rng.randrange(10**9), **random_greedy_config(rng))
        prog = to_program(vs, seed=rng.randrange(10**9))
        if prog is not None and (best is None or vs.cost() < best[0]):
            best = (vs.cost(), tuple(sorted(vs.vals, key=vs.birth.get)))
            res.offer(p, prog, t0)
    return best[1]


def _make_ls_solver(mix):
    def solve(p: Puzzle, budget: float, seed: int, temp: float = 0.35, **_) -> Result:
        from .search import run_local_search
        rng, res, t0 = random.Random(seed), Result(), time.time()
        start = _seed_state(p, rng, res, t0, budget)
        ls = run_local_search(p, res, t0, budget, start, rng, mix, temp)
        res.stats = ls.stats
        return res
    return solve


def _greedy_seeds(p: Puzzle, rng: random.Random, res: Result, t0: float, n: int, constructor=None):
    """n distinct register-feasible constructions, birth-ordered."""
    build = constructor or (lambda seed: greedy_construct(p, seed=seed, **random_greedy_config(rng)))
    seeds = []
    while len(seeds) < n:
        vs = build(rng.randrange(10**9))
        prog = to_program(vs, seed=rng.randrange(10**9))
        if prog is None:
            continue
        res.offer(p, prog, t0)
        seeds.append(tuple(sorted(vs.vals, key=vs.birth.get)))
    return seeds


def solve_evo(p: Puzzle, budget: float, seed: int, pop: int = 6, burst: float = 8.0, frac: float = 0.35,
              **_) -> Result:
    """Step 3: population of local searches with transplant crossover."""
    from .population import run_population
    rng, res, t0 = random.Random(seed), Result(), time.time()
    seeds = _greedy_seeds(p, rng, res, t0, pop)
    res.stats = run_population(p, res, t0, budget, rng, seeds, burst=burst, frac=frac)
    return res


def solve_evo_diverse(p: Puzzle, budget: float, seed: int, pop: int = 6, burst: float = 8.0,
                      frac: float = 0.35, **_) -> Result:
    """Step 4: as evo, but half of the population comes from the diverse constructor."""
    from .construct import diverse_construct, random_diverse_config
    from .population import run_population
    rng, res, t0 = random.Random(seed), Result(), time.time()
    div = lambda s: diverse_construct(p, seed=s, **random_diverse_config(rng))
    seeds = _greedy_seeds(p, rng, res, t0, pop // 2) + _greedy_seeds(p, rng, res, t0, pop - pop // 2, div)
    res.stats = run_population(p, res, t0, budget, rng, seeds, burst=burst, frac=frac)
    return res


SOLVERS = {
    "greedy": solve_greedy,
    "walk": _make_ls_solver((1.0, 0.0, 0.0)),      # baseline: single-value moves only
    "repair": _make_ls_solver((0.0, 1.0, 0.0)),    # ruin & MITM repair only
    "reroute": _make_ls_solver((0.0, 0.0, 1.0)),   # private-chain reroute only
    "deep": _make_ls_solver((0.4, 0.2, 0.4)),      # Step-2 engine: all three
    "deep_nowalk": _make_ls_solver((0.0, 0.3, 0.7)),  # same moves as the Step-3 bursts
    "evo": solve_evo,
    "evo_div": solve_evo_diverse,
}
