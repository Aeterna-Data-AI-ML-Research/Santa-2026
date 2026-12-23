"""Constructors that build a realisable value set from the starting values only.

`greedy_construct` is the Step-1 baseline: targets in ascending order, each one
either derived in one operation or split as n = q*a + r (or (q+1)*a - r') around
an existing value a, recursing on q and r.
"""
from __future__ import annotations

import math
import random

from .core import Puzzle
from .valueset import ValueSet


def one_step(n: int, vals: set[int], limit: int) -> bool:
    """True if n = x op y for some x, y in vals."""
    for x in vals:
        y = n - x
        if y > 0 and y in vals:
            return True
        if x > n and (x - n) in vals:
            return True
        if (n + x) in vals:
            return True
        if x > 1 and n % x == 0 and (n // x) in vals:
            return True
        if x % n == 0 and (x // n) in vals and x != n:
            return True
        if x > 1 and n * x <= limit and (n * x) in vals:
            return True
    return False


class _Builder:
    """Recursive q*a + r decomposition over a bounded set of live operands.

    `pool` holds long-lived values (starts and recent targets, at most
    `pool_cap`); `local` holds the temporaries of the target being built. Only
    pool | local may be used as operands, which bounds register pressure.
    """

    def __init__(self, vs: ValueSet, rng: random.Random, width: int, pool_cap: int):
        self.vs, self.rng, self.width, self.pool_cap = vs, rng, width, pool_cap
        self.limit = vs.limit
        self.pool: list[int] = list(vs.starts)
        self.local: set[int] = set()
        self.avail: set[int] = set(vs.starts)

    def _add(self, n: int) -> None:
        self.vs.add(n)
        self.local.add(n)
        self.avail.add(n)

    def est(self, n: int) -> float:
        if n == 0 or n in self.avail:
            return 0.0
        if one_step(n, self.avail, self.limit):
            return 1.0
        return 2.0 + n.bit_length() / 12.0

    def build(self, n: int, depth: int = 0) -> None:
        avail = self.avail
        if n in avail:
            return
        if n in self.vs.vals or one_step(n, avail, self.limit):
            self._add(n)
            return
        if depth > 60:
            raise RecursionError("decomposition did not converge")
        below = sorted((a for a in avail if 2 <= a <= n), reverse=True)
        if not below:  # n is smaller than every live value: bootstrap 1 and 2
            if 1 not in avail:
                self._add(1)  # x / x
            if 2 not in avail:
                self._add(2)  # 1 + 1
            self.build(n, depth + 1)
            return
        cands = below[: self.width]
        extra = below[self.width:]
        if extra:
            cands += self.rng.sample(extra, min(len(extra), self.width // 2))
        best = None
        for a in cands:
            q, r = divmod(n, a)
            opts = [(q, r)]
            if r and (q + 1) * a <= self.limit:
                opts.append((q + 1, a - r))
            for qq, rr in opts:
                cost = self.est(qq) + self.est(rr) + (qq > 1) + (rr > 0)
                cost += self.rng.random() * 0.3
                if best is None or cost < best[0]:
                    best = (cost, a, qq, rr)
        _, a, q, r = best
        if q > 1:
            self.build(q, depth + 1)
            self._add(q * a)
        if r:
            self.build(r, depth + 1)
        self._add(n)

    def finish_target(self, t: int) -> None:
        """Temporaries die; the target joins the long-lived pool (FIFO eviction)."""
        self.local.clear()
        if t not in self.pool:
            self.pool.append(t)
        starts = self.vs.starts
        while len(self.pool) > self.pool_cap:
            for i, v in enumerate(self.pool):
                if v not in starts and v not in (1, 2):
                    self.pool.pop(i)
                    break
            else:
                break
        self.avail = set(self.pool)


def greedy_construct(p: Puzzle, seed: int = 0, width: int = 24, shuffle: float = 0.0,
                     pool_cap: int = 30) -> ValueSet:
    """Baseline constructor. `shuffle` in [0,1] perturbs the ascending target order."""
    rng = random.Random(seed)
    vs = ValueSet(p)
    b = _Builder(vs, rng, width, pool_cap)
    order = sorted(p.targets, key=lambda t: math.log2(t) + rng.random() * shuffle * 20)
    for t in order:
        b.build(t)
        b.finish_target(t)
    vs.prune(rng)
    assert vs.is_closed() and p.targets <= vs.vals
    return vs


# --------------------------------------------------------------------------
# Step 4: richer, diverse constructor
# --------------------------------------------------------------------------
def _pair_values(w: int, xs, limit: int):
    for x in xs:
        s = w + x
        if s <= limit:
            yield s
        if w != x:
            yield abs(w - x)
        m = w * x
        if m <= limit:
            yield m
        if x > 1 and w % x == 0:
            yield w // x
        if w > 1 and x % w == 0:
            yield x // w


class _Builder2(_Builder):
    """Decomposition over a much larger candidate set.

    P1 = {x op y : x, y live} is maintained incrementally, so any one-op value
    is known to cost 1 and may serve as the radix `a` in n = q*a ± r. Among the
    best-scoring splits we pick with a softmax (temperature `tau`) for diversity.
    """

    def __init__(self, vs, rng, width, pool_cap, tau: float, sample: int):
        super().__init__(vs, rng, width, pool_cap)
        self.tau, self.sample = tau, sample
        self._reset_p1()

    def _reset_p1(self):
        self.p1: set[int] = set()
        av = list(self.avail)
        for i, w in enumerate(av):
            self.p1.update(_pair_values(w, av[: i + 1], self.limit))
        self.p1_list = list(self.p1)

    def _add(self, n: int) -> None:
        if n not in self.avail:
            new = list(_pair_values(n, list(self.avail) + [n], self.limit))
            self.p1.update(new)
            self.p1_list.extend(new)
        super()._add(n)

    def est(self, n: int) -> float:
        if n == 0 or n in self.avail:
            return 0.0
        if n in self.p1:
            return 1.0
        return 2.0 + n.bit_length() / 11.0

    def build(self, n: int, depth: int = 0) -> None:
        if n in self.avail:
            return
        if n in self.vs.vals or n in self.p1:
            self._add(n)
            return
        if depth > 60:
            raise RecursionError("decomposition did not converge")
        live = [a for a in self.avail if 2 <= a <= n]
        if not live:
            if 1 not in self.avail:
                self._add(1)
            if 2 not in self.avail:
                self._add(2)
            self.build(n, depth + 1)
            return
        k = min(self.sample, len(self.p1_list))
        extra = [a for a in self.rng.sample(self.p1_list, k) if 2 <= a <= n]
        options = []
        for a in live + extra:
            ca = 0.0 if a in self.avail else 1.0
            q, r = divmod(n, a)
            cand = [(q, r)]
            if r and (q + 1) * a <= self.limit:
                cand.append((q + 1, a - r))
            for qq, rr in cand:
                if qq == 1 and ca == 0 and rr == 0:
                    continue
                score = ca + self.est(qq) + self.est(rr) + (qq > 1) + (rr > 0)
                options.append((score, a, qq, rr))
        options.sort(key=lambda o: o[0])
        top = options[:6]
        weights = [math.exp(-(o[0] - top[0][0]) / self.tau) for o in top]
        _, a, q, r = self.rng.choices(top, weights)[0]
        if a not in self.avail:
            self._add(a)  # one op from live values
        if q > 1:
            self.build(q, depth + 1)
            self._add(q * a)
        if r:
            self.build(r, depth + 1)
        self._add(n)

    def finish_target(self, t: int) -> None:
        super().finish_target(t)
        self._reset_p1()


def diverse_construct(p: Puzzle, seed: int = 0, pool_cap: int = 18, tau: float = 0.5,
                      sample: int = 400, order: str = "asc") -> ValueSet:
    """Step-4 constructor: randomised, P1-aware decomposition with bounded live pool."""
    rng = random.Random(seed)
    vs = ValueSet(p)
    b = _Builder2(vs, rng, width=24, pool_cap=pool_cap, tau=tau, sample=sample)
    ts = sorted(p.targets)
    if order == "random":
        rng.shuffle(ts)
    elif order == "jitter":
        ts.sort(key=lambda t: math.log2(t) + rng.gauss(0, 4))
    for t in ts:
        b.build(t)
        b.finish_target(t)
    vs.prune(rng)
    assert vs.is_closed() and p.targets <= vs.vals
    return vs


def random_diverse_config(rng: random.Random) -> dict:
    return {"pool_cap": rng.choice((6, 8, 10)), "tau": rng.choice((0.25, 0.5, 1.0)),
            "sample": rng.choice((200, 400, 800)), "order": rng.choice(("asc", "jitter", "random"))}
