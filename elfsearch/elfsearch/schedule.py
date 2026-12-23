"""Turn a realisable value set into a register program that fits the machine.

1. `ordered_closure` derives values in a priority order (a heap instead of a
   FIFO) and gives each value the recipe whose operands were derived most
   recently, which keeps live ranges short.
2. `schedule_recipe` list-schedules the needed values and allocates physical
   registers, reusing the register of an operand that dies at the instruction.
`to_program` tries several priority orders and returns the first program whose
peak live count fits; every returned program is replay-verified.
"""
from __future__ import annotations

import heapq
import random
from collections import defaultdict

from .core import Puzzle, replay
from .valueset import ValueSet


def ordered_closure(vs: ValueSet, prio: dict, prefer: dict | None = None):
    starts = vs.starts
    time = {s: -1 for s in starts}
    need, watch, heap = {}, defaultdict(list), []
    queued = set()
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
        elif c not in queued:
            queued.add(c)
            heapq.heappush(heap, (prio.get(c, 0), c))
    order, recipe = [], {}
    while heap:
        _, c = heapq.heappop(heap)
        if c in time:
            continue
        best = None
        pr = prefer.get(c) if prefer else None
        if pr is not None and pr[1] in time and pr[2] in time:
            best = (0, pr)
        for key in (() if best else vs.inv[c]):
            if key[0] != c:
                continue
            _, op, a, b = key
            if a in time and b in time:
                sc = min(time[a], time[b])
                if best is None or sc > best[0]:
                    best = (sc, (op, a, b))
        time[c] = len(order)
        order.append(c)
        recipe[c] = best[1]
        for k2 in watch.get(c, ()):
            left = need[k2] - 1
            need[k2] = left
            if left == 0 and k2[0] not in time and k2[0] not in queued:
                queued.add(k2[0])
                heapq.heappush(heap, (prio.get(k2[0], 0), k2[0]))
    return order, recipe


def _needed(p: Puzzle, recipe: dict) -> set[int]:
    need, stack = set(), [t for t in p.targets if t not in p.start_set]
    while stack:
        v = stack.pop()
        if v in need or v in p.start_set:
            continue
        need.add(v)
        _, a, b = recipe[v]
        stack.append(a)
        stack.append(b)
    return need


def schedule_recipe(p: Puzzle, recipe: dict, rank: dict, greed: float = 1.0, cap: int | None = None):
    """List-schedule needed values. Returns (program, peak) or None if over `cap`."""
    cap = p.registers if cap is None else cap
    need = _needed(p, recipe)
    uses: dict[int, int] = {}
    consumers: dict[int, list[int]] = defaultdict(list)
    waiting: dict[int, int] = {}
    for c in need:
        _, a, b = recipe[c]
        ops = {a, b}
        waiting[c] = sum(1 for o in ops if o in need)
        for o in ops:
            uses[o] = uses.get(o, 0) + 1
            consumers[o].append(c)
    reg_of: dict[int, int] = {}
    free = []
    for i, s in enumerate(p.starts):
        if uses.get(s, 0):
            reg_of[s] = i
        else:
            free.append(i)
    free.extend(range(len(p.starts), cap))
    free.reverse()
    ready = [c for c in need if waiting[c] == 0]
    program, peak = [], len(reg_of)
    while ready:
        best, best_score = 0, None
        for idx, c in enumerate(ready):
            _, a, b = recipe[c]
            freed = (uses[a] == 1) + (b != a and uses[b] == 1)
            score = greed * 1000 * (freed - (1 if uses.get(c, 0) else 0)) - rank[c]
            if best_score is None or score > best_score:
                best, best_score = idx, score
        c = ready[best]
        ready[best] = ready[-1]
        ready.pop()
        op, a, b = recipe[c]
        ra, rb = reg_of[a], reg_of[b]
        dying = []
        uses[a] -= 1
        if uses[a] == 0:
            dying.append(a)
        if b != a:
            uses[b] -= 1
            if uses[b] == 0:
                dying.append(b)
        if dying:
            dest = reg_of.pop(dying[0])
            for d in dying[1:]:
                free.append(reg_of.pop(d))
        elif free:
            dest = free.pop()
        else:
            return None
        program.append([op, ra, rb, dest])
        if uses.get(c, 0):
            reg_of[c] = dest
            peak = max(peak, len(reg_of))
        else:
            free.append(dest)
        for nxt in consumers.get(c, ()):
            waiting[nxt] -= 1
            if waiting[nxt] == 0:
                ready.append(nxt)
    return (program, peak) if len(program) == len(need) else None


def peak_of(vs: ValueSet, prio: dict, greed: float = 1.0) -> int:
    order, recipe = ordered_closure(vs, prio)
    res = schedule_recipe(vs.p, recipe, {v: i for i, v in enumerate(order)}, greed, cap=4096)
    return res[1] if res else 10**9


def to_program(vs: ValueSet, tries: int = 12, seed: int = 0, want_peak: bool = False,
               prefer: dict | None = None):
    """Schedule a closed value set. Returns a replay-verified program (or None).

    With want_peak=True returns (program_or_None, best_peak_seen).
    """
    p = vs.p
    if not vs.targets <= vs.closure()[0]:
        return (None, 10**9) if want_peak else None
    rng = random.Random(seed)
    birth = vs.birth
    best_peak = 10**9
    for t in range(tries):
        if t == 0:
            prio = birth
        else:
            jitter = 2 + 6 * t
            prio = {v: b + rng.random() * jitter for v, b in birth.items()}
        order, recipe = ordered_closure(vs, prio, prefer if t == 0 else None)
        rank = {v: i for i, v in enumerate(order)}
        for greed in ((0.0, 1.0) if prefer and t == 0 else (1.0, 0.0)):
            res = schedule_recipe(p, recipe, rank, greed, cap=4096)
            if res is None:
                continue
            program, peak = res
            best_peak = min(best_peak, peak)
            if peak <= p.registers:
                res = schedule_recipe(p, recipe, rank, greed)
                if res is not None:
                    replay(p, res[0])  # raises if the scheduler is wrong
                    return (res[0], peak) if want_peak else res[0]
    return (None, best_peak) if want_peak else None


def recipes_of(p: Puzzle, program) -> dict:
    """value -> (op, a_value, b_value) as computed by a replayed program."""
    regs = list(p.starts) + [None] * (p.registers - len(p.starts))
    out = {}
    for op, a, b, d in program:
        x, y = regs[a], regs[b]
        v = {"+": x + y, "-": x - y, "*": x * y, "/": x // y if op == "/" else 0}[op]
        regs[d] = v
        out.setdefault(v, (op, x, y))
    return out
