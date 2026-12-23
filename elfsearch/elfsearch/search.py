"""Local search over value sets (Step 2).

Two move families, both independent implementations:

* walk   – add one candidate value w (derivable from V and related to >= 2
           pairs of V), then drop helpers that became redundant.
* repair – ruin & recreate: remove 1–3 helpers plus every helper that only
           they supported, then re-derive each lost target with 1–2 NEW values
           found by vectorised meet-in-the-middle (mitm.P1Table).

Acceptance is simulated-annealing on |V| (equal-cost moves always accepted, so
the search walks plateaus). Register feasibility is checked whenever the cost
beats the best feasible program; the state falls back to the last feasible set
if it stays infeasible too long.
"""
from __future__ import annotations

import math
import random
import time

from .construct import _Builder, one_step
from .core import Puzzle
from .bulk import bulk_valueset
from .mitm import P1Table
from .schedule import recipes_of, to_program
from .valueset import ValueSet


class LocalSearch:
    def __init__(self, p: Puzzle, values, rng: random.Random, track_pairs: bool = True):
        self.p, self.rng = p, rng
        self.track_pairs = track_pairs
        values = list(values)  # keep caller's order: it is the scheduling priority (birth)
        self.vs = ValueSet(p, values, track_pairs=True) if track_pairs else bulk_valueset(p, values, order=values)
        self.feasible_vals = self.ordered()
        self.prefer: dict | None = None
        self.stats = {"walk": [0, 0, 0], "repair": [0, 0, 0], "reroute": [0, 0, 0], "sched_fail": 0}

    # ---------------------------------------------------------------- utils
    def ordered(self) -> tuple[int, ...]:
        """Values in birth order (the scheduler's priority)."""
        b = self.vs.birth
        return tuple(sorted(self.vs.vals, key=lambda v: b.get(v, 0)))

    def _neighbours(self, values) -> set[int]:
        vs, out = self.vs, set()
        for w in values:
            for key in vs.inv.get(w, ()):
                out.update((key[0], key[2], key[3]))
        return {h for h in out if h in vs.vals and h not in vs.starts and h not in vs.targets}

    def _prune_local(self, around, extra: int = 6) -> list[int]:
        vs, rng = self.vs, self.rng
        cand = list(self._neighbours(around) - set(around))
        helpers = vs.helpers()
        if helpers:
            cand += rng.sample(helpers, min(extra, len(helpers)))
        rng.shuffle(cand)
        removed = []
        for h in cand:
            if h in vs.vals and vs.removable(h):
                vs.remove(h)
                removed.append(h)
        return removed

    def _accept(self, delta: int, temp: float) -> bool:
        return delta <= 0 or (temp > 0 and self.rng.random() < math.exp(-delta / temp))

    def _revert(self, *_ignored) -> None:
        """Restore V exactly to the snapshot taken at the start of the last move."""
        vs, snap = self.vs, self._snap
        for w in [v for v in vs.vals if v not in snap]:
            vs.remove(w)
        for w in snap:
            if w not in vs.vals:
                vs.add(w)

    # ---------------------------------------------------------------- moves
    def move_walk(self, temp: float):

        self._snap = set(self.vs.vals)
        vs = self.vs
        w = vs.random_candidate(self.rng)
        if w is None:
            return None
        vs.add(w)
        removed = self._prune_local([w])
        delta = 1 - len(removed)
        st = self.stats["walk"]
        st[0] += 1
        if self._accept(delta, temp):
            st[1] += 1
            st[2] += max(0, -delta)
            self.last_change = ([w], removed)
            return delta
        self._revert([w], removed)
        return None

    def move_repair(self, temp: float, max_new: int = 4):
        """Remove helpers R, then repair lost values upstream-first.

        Each lost value u (smallest birth first) is re-derived with one new
        value from the P1 table built on the currently derivable set; a lost
        helper that cannot be repaired is dropped instead (its dependants are
        handled in later iterations). A lost target that cannot be repaired
        with one value may use two (depth 2a / 2b); otherwise the move aborts.
        """
        self._snap = set(self.vs.vals)
        vs, rng = self.vs, self.rng
        helpers = vs.helpers()
        if not helpers:
            return None
        k = rng.choices((1, 2, 3), (0.5, 0.35, 0.15))[0]
        R = rng.sample(helpers, min(k, len(helpers)))
        st = self.stats["repair"]
        st[0] += 1
        removed, added = [], []
        for h in R:
            vs.remove(h)
            removed.append(h)
        table, table_size, ok = None, -1, True
        for _ in range(64):
            derived, _, _ = vs.closure()
            lost = vs.vals - derived
            if not lost:
                break
            if len(added) > max_new:
                ok = False
                break
            u = min(lost, key=lambda v: vs.birth.get(v, 0))
            if table is None or len(derived) != table_size:
                table, table_size = P1Table(derived, vs.limit), len(derived)
            hit = table.depth1(u, rng, max_hits=8)
            new = [rng.choice(hit)[0]] if hit else None
            if new is None and u in vs.targets:
                hit2 = table.depth2a(u, rng, max_hits=4) or table.depth2b(u, rng, sample=32, max_hits=4)
                if hit2:
                    w1, _, w2, _ = rng.choice(hit2)
                    new = [w1, w2]
            if new is None:
                if u in vs.targets:
                    ok = False
                    break
                vs.remove(u)
                removed.append(u)
                continue
            for w in new:
                if vs.add(w):
                    added.append(w)
        else:
            ok = False
        if ok:
            ok = vs.is_closed()
        if not ok:
            self._revert(added, removed)
            return None
        pruned = self._prune_local(added, extra=4)
        delta = len(added) - len(removed) - len(pruned)
        if self._accept(delta, temp):
            st[1] += 1
            st[2] += max(0, -delta)
            self.last_change = (added, removed + pruned)
            return delta
        self._revert(added, removed + pruned)
        return None

    def _cone(self, recipe, roots) -> set[int]:
        vs, out, stack = self.vs, set(), list(roots)
        while stack:
            v = stack.pop()
            if v in out or v in vs.starts:
                continue
            out.add(v)
            _, a, b = recipe[v]
            stack.append(a)
            stack.append(b)
        return out

    def move_reroute(self, temp: float, n_targets: int = 1):
        """Drop the private chain of 1-2 targets and rebuild them from all of V."""
        self._snap = set(self.vs.vals)
        vs, rng = self.vs, self.rng
        targets = [t for t in vs.targets if t not in vs.starts]
        picked = rng.sample(targets, n_targets)
        _, recipe, _ = vs.closure()
        others = self._cone(recipe, [t for t in targets if t not in picked])
        mine = self._cone(recipe, picked)
        private = [h for h in mine if h not in others and h not in vs.targets]
        if not private:
            return None
        st = self.stats["reroute"]
        st[0] += 1
        removed = []
        for h in private:
            vs.remove(h)
            removed.append(h)
        derived, _, _ = vs.closure()
        lost = vs.vals - derived
        if not lost <= set(picked):
            self._revert([], removed)
            return None
        before = set(vs.vals)
        table = P1Table(derived, vs.limit)
        budget = len(removed)  # rebuilding with more values than we freed cannot win
        for t in sorted(lost):
            derived_now = vs.closure()[0]
            if t in derived_now:
                continue
            if len(vs.vals) - len(before) >= budget + 1:
                break
            hit = table.depth1(t, rng, max_hits=8)
            if hit:
                vs.add(rng.choice(hit)[0])
                continue
            hit2 = table.depth2a(t, rng, max_hits=4) or table.depth2b(t, rng, sample=32, max_hits=4)
            if hit2:
                w1, _, w2, _ = rng.choice(hit2)
                vs.add(w1)
                vs.add(w2)
                continue
            b = _Builder(vs, rng, width=rng.choice((8, 16, 24)), pool_cap=10**9)
            b.avail = set(derived_now)
            vs.remove(t)
            try:
                b.build(t)
            except RecursionError:
                pass
            if t not in vs.vals:
                vs.add(t)
        added = [v for v in vs.vals if v not in before]
        if not vs.is_closed() or not vs.targets <= vs.vals:
            self._revert(added, removed)
            return None
        pruned = self._prune_local(added, extra=4)
        delta = len(added) - len(removed) - len(pruned)
        if self._accept(delta, temp):
            st[1] += 1
            st[2] += max(0, -delta)
            self.last_change = (added, removed + pruned)
            return delta
        self._revert(added, removed + pruned)
        return None

    def run(self, res, t0: float, until: float, mix=(0.4, 0.2, 0.4), temp: float = 0.35,
            cap: int | None = None) -> None:
        """Run moves until wall-clock `until`, staying inside the register budget.

        Every accepted move is scheduled at once; if no 48-register program is
        found the move is undone. The state is therefore always feasible, and
        every improvement is offered to `res` as a verified program.
        """
        p, rng = self.p, self.rng
        while time.time() < until:
            x = rng.random()
            if x < mix[0] and self.track_pairs:
                d = self.move_walk(temp)
            elif x < mix[0] + mix[1]:
                d = self.move_repair(temp)
            else:
                d = self.move_reroute(temp, n_targets=1 if rng.random() < 0.7 else 2)
            if d is None:
                continue
            if cap is not None and self.vs.cost() > cap:  # stay close to the incumbent
                self.stats["cap_reject"] = self.stats.get("cap_reject", 0) + 1
                self._revert(*self.last_change)
                continue
            prog = to_program(self.vs, tries=1, seed=rng.randrange(10**9), prefer=self.prefer)
            if prog is None:
                self.stats["sched_fail"] += 1
                self._revert(*self.last_change)
                continue
            self.prefer = recipes_of(p, prog)
            for v in [v for v in self.vs.vals if v not in self.prefer and v not in self.vs.starts]:
                self.vs.remove(v)  # drop values the program does not use: cost == length
            self.feasible_vals = self.ordered()
            n = len(prog)
            self.stats["len_max"] = max(self.stats.get("len_max", 0), n)
            self.stats["len_end"] = n
            if len(prog) < (res.best or 10**9):
                res.offer(p, prog, t0)


def run_local_search(p: Puzzle, res, t0: float, budget: float, start_values, rng: random.Random,
                     mix=(1.0, 0.0, 0.0), temp: float = 0.35, check_every: int = 60):
    """Single-trajectory driver. mix = probabilities of (walk, repair, reroute)."""
    ls = LocalSearch(p, start_values, rng, track_pairs=mix[0] > 0)
    ls.run(res, t0, t0 + budget, mix, temp)
    return ls
