"""Synthetic benchmark instances with a planted solution.

We run a random 48-register program from the real puzzle's starting values and
pick targets among its values so that their bit-length profile matches the real
puzzle. The pruned program is a known upper bound (UB), so solver quality can
be measured as the gap to UB on instances that look like the real one.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass

from .core import Puzzle, apply_op, replay
from .schedule import to_program
from .valueset import ValueSet


@dataclass
class PlantedInstance:
    puzzle: Puzzle
    witness: list
    ub: int


def _random_program(base: Puzzle, rng: random.Random, n_ops: int):
    regs = list(base.starts) + [None] * (base.registers - len(base.starts))
    seen = set(base.starts)
    prog, values = [], []
    weights = {"*": 0.30, "+": 0.32, "-": 0.32, "/": 0.06}
    ops, w = list(weights), list(weights.values())
    while len(prog) < n_ops:
        live = [i for i, v in enumerate(regs) if v is not None]
        recent = live[-12:] if len(live) > 12 else live
        a = rng.choice(recent if rng.random() < 0.6 else live)
        b = rng.choice(live)
        op = rng.choices(ops, w)[0]
        v = apply_op(op, regs[a], regs[b], base.limit)
        if v is None or v in seen:
            continue
        empty = [i for i, x in enumerate(regs) if x is None]
        d = empty[0] if empty and rng.random() < 0.7 else rng.randrange(base.registers)
        if d < len(base.starts) and rng.random() < 0.8:
            continue  # mostly keep starting values available
        regs[d] = v
        seen.add(v)
        prog.append([op, a, b, d])
        values.append(v)
    return prog, values


def make_planted(base: Puzzle, seed: int, n_ops: int = 240) -> PlantedInstance:
    rng = random.Random(seed)
    want_bits = sorted(math.log2(t) for t in base.targets)
    for _ in range(200):
        prog, values = _random_program(base, rng, n_ops)
        pool = [v for v in values if v not in base.start_set]
        if max(math.log2(v) for v in pool) < want_bits[-1] - 1:
            continue
        chosen: set[int] = set()
        for bits in want_bits:
            ranked = sorted((v for v in pool if v not in chosen), key=lambda v: abs(math.log2(v) - bits))
            chosen.add(rng.choice(ranked[:3]))
        puzzle = Puzzle(f"planted_{seed}", base.starts, frozenset(chosen), base.limit, base.registers)
        replay(puzzle, prog)
        # tighten the planted bound: prune the witness's value set and reschedule
        vs = ValueSet(puzzle, values)
        vs.prune(rng)
        tight = to_program(vs, tries=20, seed=seed)
        witness = tight if tight is not None and len(tight) < len(prog) else prog
        return PlantedInstance(puzzle, witness, len(witness))
    raise RuntimeError("could not plant an instance with the requested profile")
