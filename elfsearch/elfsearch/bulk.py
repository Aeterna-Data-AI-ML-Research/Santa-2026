"""Vectorised construction of a ValueSet and cost-aware union pruning (Step 3).

`bulk_valueset` builds the same triple index as repeated ValueSet.add, but in
O(|V|^2) NumPy work instead of Python loops (unions of two parents reach
~900 values).

`min_cone` shrinks a closed value set: it repeatedly picks, for every value, the
recipe that is cheapest given which values are already "paid for" (a Knuth /
Dijkstra-style shortest-derivation pass on the AND-OR graph), then keeps only the
values that the targets need. Re-weighting for a few rounds lets shared values
win over private chains. This is a heuristic, not an exact minimum.
"""
from __future__ import annotations

import heapq
import random
from collections import defaultdict

import numpy as np

from .core import Puzzle
from .valueset import ValueSet


def bulk_triples(values, limit: int) -> set:
    d = np.array(sorted(values), dtype=np.int64)
    n = len(d)
    i, j = np.triu_indices(n)
    a, b = d[i], d[j]
    out = set()

    def emit(c, x, y, op, mask):
        cm = c[mask]
        hit = np.isin(cm, d)
        xs, ys, cs = x[mask][hit], y[mask][hit], cm[hit]
        keep = (cs != xs) & (cs != ys)
        for cc, xx, yy in zip(cs[keep].tolist(), xs[keep].tolist(), ys[keep].tolist()):
            out.add((cc, op, xx, yy))

    s = a + b
    emit(s, a, b, "+", s <= limit)
    emit(b - a, b, a, "-", b > a)
    ok = a.astype(np.float64) * b.astype(np.float64) < limit * 0.999
    emit(np.where(ok, a * np.where(ok, b, 0), 0), a, b, "*", ok)
    q_ok = (b % a == 0)
    emit(np.where(q_ok, b // a, 0), b, a, "/", q_ok)
    # border products (float rounding): exact check in Python
    border = (~ok) & (a.astype(np.float64) * b.astype(np.float64) < limit * 1.001)
    vals = set(d.tolist())
    for x, y in zip(a[border].tolist(), b[border].tolist()):
        c = x * y
        if c <= limit and c in vals and c not in (x, y):
            out.add((c, "*", x, y))
    return out


def bulk_valueset(p: Puzzle, values, order=None) -> ValueSet:
    vs = ValueSet(p)
    allv = set(values) | set(p.starts)
    for k in bulk_triples(allv, p.limit):
        vs._link(k)
    vs.vals = set(allv)
    seq = list(order) if order is not None else sorted(allv)
    for v in seq:
        if v in allv and v not in vs.birth:
            vs.birth[v] = vs._clock
            vs._clock += 1
    for v in allv:
        if v not in vs.birth:
            vs.birth[v] = vs._clock
            vs._clock += 1
    return vs


def _cheapest_recipes(vs: ValueSet, price: dict, rng: random.Random):
    """Knuth-style shortest derivation: cost(c) = price(c) + cost(a) + cost(b)."""
    starts = vs.starts
    cost = {s: 0.0 for s in starts}
    recipe = {}
    need, watch, heap = {}, defaultdict(list), []
    for key in vs.tri:
        c, _, a, b = key
        if c in starts:
            continue
        n = (a not in starts) + (b != a and b not in starts)
        if a not in starts:
            watch[a].append(key)
        if b != a and b not in starts:
            watch[b].append(key)
        if n:
            need[key] = n
        else:
            heapq.heappush(heap, (price[c] + rng.random() * 1e-3, c, key))
    while heap:
        cst, c, key = heapq.heappop(heap)
        if c in cost:
            continue
        cost[c] = cst
        recipe[c] = (key[1], key[2], key[3])
        for k2 in watch.get(c, ()):
            left = need[k2] - 1
            need[k2] = left
            if left == 0 and k2[0] not in cost:
                _, _, x, y = k2
                tot = price[k2[0]] + cost[x] + (cost[y] if y != x else 0.0)
                heapq.heappush(heap, (tot + rng.random() * 1e-3, k2[0], k2))
    return recipe


def _cone(vs: ValueSet, recipe) -> set[int]:
    out, stack = set(), [t for t in vs.targets if t not in vs.starts]
    while stack:
        v = stack.pop()
        if v in out or v in vs.starts:
            continue
        out.add(v)
        _, a, b = recipe[v]
        stack.append(a)
        stack.append(b)
    return out


def min_cone(vs: ValueSet, rng: random.Random, rounds: int = 4, prefer=None) -> set[int]:
    """Return a small subset of V (plus starts) that still derives every target."""
    prefer = prefer or set()
    price = {v: (0.6 if v in prefer else 1.0) for v in vs.vals}
    best = None
    for _ in range(rounds):
        recipe = _cheapest_recipes(vs, price, rng)
        cone = _cone(vs, recipe)
        if best is None or len(cone) < len(best):
            best = cone
        # values already in the cone become cheap: encourages sharing
        for v in vs.vals:
            price[v] = 0.15 if v in cone else 1.0 + rng.random() * 0.2
    return best
