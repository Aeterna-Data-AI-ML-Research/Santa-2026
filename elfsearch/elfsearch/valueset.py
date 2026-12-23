"""Value-set state with an incremental triple index.

A program is represented by the set V of values it computes. Inside V, every
relation c = a op b (a, b, c all in V) is a *triple*. V is realisable iff every
value is reachable from the starting values through triples (a Horn closure),
and the program length is |V \\ starts|. Instruction order and register use are
recovered later by `schedule`.
"""
from __future__ import annotations

import random
from collections import Counter, defaultdict, deque

from .core import Puzzle

Triple = tuple  # (c, op, a, b): c = a op b


def _results_as_operand(w: int, x: int, limit: int):
    """Yield (result, op, a, b) for every legal op combining w and x."""
    s = w + x
    if s <= limit:
        yield s, "+", min(w, x), max(w, x)
    if w > x:
        yield w - x, "-", w, x
    elif x > w:
        yield x - w, "-", x, w
    m = w * x
    if m <= limit:
        yield m, "*", min(w, x), max(w, x)
    if x > 1 and w % x == 0 and w != x:
        yield w // x, "/", w, x
    if w > 1 and x % w == 0 and w != x:
        yield x // w, "/", x, w
    if w == x and w > 0:
        yield 1, "/", w, w


class ValueSet:
    """Mutable value set with triple index, closure test and pruning."""

    def __init__(self, puzzle: Puzzle, values=(), track_pairs: bool = False):
        self.p = puzzle
        self.limit = puzzle.limit
        self.starts = puzzle.start_set
        self.targets = puzzle.targets
        self.vals: set[int] = set()
        self.tri: set[Triple] = set()
        self.inv: dict[int, set[Triple]] = defaultdict(set)
        self.track_pairs = track_pairs
        self.pairs: Counter = Counter()
        self.cand_list: list[int] = []
        self.cand_pos: dict[int, int] = {}
        self.birth: dict[int, int] = {}
        self._clock = 0
        for v in self.starts:
            self.add(v)
        for v in values:
            self.add(v)

    # ------------------------------------------------------------------ basics
    def __contains__(self, v: int) -> bool:
        return v in self.vals

    def __len__(self) -> int:
        return len(self.vals)

    def cost(self) -> int:
        """Instructions needed if every value in V is computed once."""
        return len(self.vals - self.starts)

    def copy_values(self) -> frozenset[int]:
        return frozenset(self.vals)

    def helpers(self) -> list[int]:
        return [v for v in self.vals if v not in self.starts and v not in self.targets]

    # ------------------------------------------------------------- mutation
    def _link(self, key: Triple) -> None:
        if key in self.tri:
            return
        self.tri.add(key)
        c, _, a, b = key
        self.inv[c].add(key)
        self.inv[a].add(key)
        self.inv[b].add(key)

    def add(self, w: int) -> bool:
        if w in self.vals or not 0 < w <= self.limit:
            return False
        vals = self.vals
        vals.add(w)
        self.birth[w] = self._clock
        self._clock += 1
        limit = self.limit
        for x in list(vals):
            # w (and x) as operands, result already present
            for r, op, a, b in _results_as_operand(w, x, limit):
                if r in vals and r != a and r != b:
                    self._link((r, op, a, b))
            if x == w:
                continue
            if w == 1 and x > 1:
                self._link((1, "/", x, x))
            # w as the result of x op y
            y = w - x
            if y > 0 and y in vals and y != w:
                self._link((w, "+", min(x, y), max(x, y)))
            y = x - w
            if y > 0 and y in vals and y != w:
                self._link((w, "-", x, y))
            y = w + x
            if y in vals:
                self._link((w, "-", y, x))
            if x > 1 and w % x == 0:
                y = w // x
                if y in vals and y != w:
                    self._link((w, "*", min(x, y), max(x, y)))
            if w > 1 and x % w == 0:
                y = x // w
                if y in vals and y != w and y > 1:
                    self._link((w, "/", x, y))
            y = w * x
            if x > 1 and y <= limit and y in vals:
                self._link((w, "/", y, x))
        if self.track_pairs:
            pairs = self.pairs
            for x in vals:
                for r, *_ in _results_as_operand(w, x, limit):
                    n = pairs[r] + 1
                    pairs[r] = n
                    if n == 2:
                        self.cand_pos[r] = len(self.cand_list)
                        self.cand_list.append(r)
        return True

    def remove(self, w: int) -> bool:
        if w not in self.vals or w in self.starts:
            return False
        for key in self.inv.pop(w, ()):
            if key in self.tri:
                self.tri.discard(key)
                for v in (key[0], key[2], key[3]):
                    if v != w:
                        self.inv[v].discard(key)
        self.vals.discard(w)
        self.birth.pop(w, None)
        if self.track_pairs:
            pairs = self.pairs
            for x in list(self.vals) + [w]:
                for r, *_ in _results_as_operand(w, x, self.limit):
                    n = pairs[r] - 1
                    pairs[r] = n
                    if n == 1:
                        self._cand_drop(r)
        return True

    def _cand_drop(self, r: int) -> None:
        i = self.cand_pos.pop(r, None)
        if i is None:
            return
        last = self.cand_list.pop()
        if last != r:
            self.cand_list[i] = last
            self.cand_pos[last] = i

    def random_candidate(self, rng: random.Random, tries: int = 30) -> int | None:
        """A value outside V that has >= 2 relations with pairs of V."""
        lst = self.cand_list
        for _ in range(tries):
            if not lst:
                return None
            w = lst[rng.randrange(len(lst))]
            if w not in self.vals and 0 < w <= self.limit:
                return w
        return None

    # -------------------------------------------------------------- closure
    def closure(self, banned: frozenset[int] | set[int] = frozenset()):
        """Horn propagation from the starts. Returns (derived, recipe, order)."""
        derived = set(self.starts)
        recipe: dict[int, tuple[str, int, int]] = {}
        order: list[int] = []
        need: dict[Triple, int] = {}
        watch: dict[int, list[Triple]] = defaultdict(list)
        queue: deque[Triple] = deque()
        for key in self.tri:
            c, _, a, b = key
            if c in derived or c in banned or a in banned or b in banned:
                continue
            n = 0
            if a not in derived:
                n += 1
                watch[a].append(key)
            if b != a and b not in derived:
                n += 1
                watch[b].append(key)
            if n:
                need[key] = n
            else:
                queue.append(key)
        while queue:
            key = queue.popleft()
            c = key[0]
            if c in derived:
                continue
            derived.add(c)
            recipe[c] = (key[1], key[2], key[3])
            order.append(c)
            for k2 in watch.get(c, ()):
                left = need[k2] - 1
                need[k2] = left
                if left == 0:
                    queue.append(k2)
        return derived, recipe, order

    def is_closed(self, banned=frozenset()) -> bool:
        derived, _, _ = self.closure(banned)
        return len(derived) >= len(self.vals) - len(banned & self.vals)

    def underivable(self, banned=frozenset()) -> set[int]:
        derived, _, _ = self.closure(banned)
        return self.vals - derived - set(banned)

    def removable(self, h: int) -> bool:
        return h not in self.starts and h not in self.targets and self.is_closed(frozenset((h,)))

    def prune(self, rng: random.Random | None = None, candidates=None) -> list[int]:
        """Greedily drop helpers that are not needed. Returns removed values."""
        removed = []
        pool = list(candidates) if candidates is not None else self.helpers()
        if rng is not None:
            rng.shuffle(pool)
        for h in pool:
            if h in self.vals and self.removable(h):
                self.remove(h)
                removed.append(h)
        return removed

    def needed(self) -> set[int]:
        """Values used by some target under the closure's first recipes."""
        _, recipe, _ = self.closure()
        need, stack = set(), [t for t in self.targets if t not in self.starts]
        while stack:
            v = stack.pop()
            if v in need or v in self.starts:
                continue
            need.add(v)
            op, a, b = recipe[v]
            stack.extend((a, b))
        return need
