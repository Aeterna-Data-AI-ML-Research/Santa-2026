"""Vectorised meet-in-the-middle lookups for repairing a lost value.

Given the derivable set D (int64-safe: every value <= limit < 2^63), build
P1 = { a op b : a, b in D } with recipes, then ask: how can u be made with one
or two NEW values?
  depth 1 : u = w op c,          w in P1, c in D          (1 new value)
  depth 2a: u = w op w',         w, w' in P1              (2 new values)
  depth 2b: u = w2 op c, w2 = w1 op d, w1 in P1, c, d in D (2 new values)
Every hit is re-verified with exact Python integers before it is returned.
"""
from __future__ import annotations

import random

import numpy as np

from .core import apply_op

OPS = np.array(["+", "-", "*", "/"])


class P1Table:
    def __init__(self, D, limit: int):
        self.limit = limit
        d = np.array(sorted(D), dtype=np.int64)
        self.d = d
        n = len(d)
        i, j = np.triu_indices(n)  # i <= j, so d[i] <= d[j]
        a, b = d[i], d[j]
        vals, A, B, O = [], [], [], []

        def put(v, x, y, op, mask):
            vals.append(v[mask]); A.append(x[mask]); B.append(y[mask]); O.append(np.full(mask.sum(), op, dtype=np.int8))

        s = a + b
        put(s, a, b, 0, s <= limit)
        diff = b - a
        put(diff, b, a, 1, diff > 0)
        prod_ok = a.astype(np.float64) * b.astype(np.float64) < limit * 0.999
        prod = np.where(prod_ok, a * np.where(prod_ok, b, 0), 0)
        put(prod, a, b, 2, prod_ok)
        div_ok = (a > 1) & (b % np.maximum(a, 1) == 0) & (a != b)
        put(np.where(div_ok, b // np.maximum(a, 1), 0), b, a, 3, div_ok)
        v = np.concatenate(vals)
        order = np.argsort(v, kind="stable")
        self.v = v[order]
        self.a = np.concatenate(A)[order]
        self.b = np.concatenate(B)[order]
        self.op = np.concatenate(O)[order]
        self.dset = set(int(x) for x in d)

    def _lookup(self, want: np.ndarray):
        """Indices into P1 for each wanted value (or -1)."""
        idx = np.searchsorted(self.v, want)
        idx = np.minimum(idx, len(self.v) - 1)
        hit = self.v[idx] == want
        return np.where(hit, idx, -1)

    def recipe(self, k: int):
        return (str(OPS[self.op[k]]), int(self.a[k]), int(self.b[k]))

    # ------------------------------------------------------------ partners
    def _partners(self, u: int, c: np.ndarray):
        """Values w such that u = w op c or u = c op w, with the op used."""
        lim = self.limit
        out = []
        m = c < u
        out.append((u - c[m], c[m], "w+c"))          # u = w + c
        m = c > u
        out.append((c[m] - u, c[m], "c-w"))          # u = c - w
        w = u + c
        m = w <= lim
        out.append((w[m], c[m], "w-c"))              # u = w - c
        m = (c > 1) & (u % np.maximum(c, 1) == 0)
        out.append((u // np.maximum(c[m], 1), c[m], "w*c"))  # u = w * c
        m = (c > u) & (c % u == 0)
        out.append((c[m] // u, c[m], "c/w"))         # u = c / w
        m = (c > 1) & (c.astype(np.float64) * u < lim * 0.999)
        out.append((c[m] * u, c[m], "w/c"))          # u = w / c
        return out

    def depth1(self, u: int, rng: random.Random, max_hits: int = 32):
        """[(w, recipe_w)] with u = w op c for c in D."""
        hits = []
        for want, _, _ in self._partners(u, self.d):
            if len(want) == 0:
                continue
            idx = self._lookup(want)
            for k in np.nonzero(idx >= 0)[0][:max_hits]:
                w = int(want[k])
                if w not in self.dset and w != u:
                    hits.append((w, self.recipe(int(idx[k]))))
        rng.shuffle(hits)
        return hits[:max_hits]

    def depth2a(self, u: int, rng: random.Random, max_hits: int = 16):
        """u = w op w' with both w, w' in P1 (new). Returns [(w, rw, w2, rw2)]."""
        hits = []
        for want, cvals, _ in self._partners(u, self.v):
            if len(want) == 0:
                continue
            idx = self._lookup(want)
            ks = np.nonzero(idx >= 0)[0]
            if len(ks) > 4 * max_hits:
                ks = np.array(rng.sample(list(ks), 4 * max_hits))
            for k in ks:
                w, w2 = int(want[k]), int(cvals[k])
                if w in self.dset or w2 in self.dset or u in (w, w2):
                    continue
                j = int(np.searchsorted(self.v, w2))
                hits.append((w, self.recipe(int(idx[k])), w2, self.recipe(j)))
                if len(hits) >= max_hits:
                    return hits
        return hits

    def depth2b(self, u: int, rng: random.Random, sample: int = 64, max_hits: int = 16):
        """u = w2 op c, w2 = w1 op d, w1 in P1. Returns [(w1, rw1, w2, rw2)]."""
        hits = []
        lim = self.limit
        dd = self.d if len(self.d) <= sample else np.array(rng.sample(list(self.d), sample), dtype=np.int64)
        for want2, _, _ in self._partners(u, self.d):
            for w2 in want2[: 4 * sample] if len(want2) > 4 * sample else want2:
                w2 = int(w2)
                if w2 in self.dset or w2 == u or not 0 < w2 <= lim:
                    continue
                for want1, dvals, _ in self._partners(w2, dd):
                    if len(want1) == 0:
                        continue
                    idx = self._lookup(want1)
                    for k in np.nonzero(idx >= 0)[0][:2]:
                        w1 = int(want1[k])
                        if w1 in self.dset or w1 in (u, w2):
                            continue
                        r2 = _find_recipe(w2, w1, int(dvals[k]), lim)
                        if r2:
                            hits.append((w1, self.recipe(int(idx[k])), w2, r2))
                            if len(hits) >= max_hits:
                                return hits
        return hits


def _find_recipe(target: int, x: int, y: int, limit: int):
    for op, a, b in (("+", x, y), ("-", x, y), ("-", y, x), ("*", x, y), ("/", x, y), ("/", y, x)):
        if apply_op(op, a, b, limit) == target:
            return (op, a, b)
    return None
