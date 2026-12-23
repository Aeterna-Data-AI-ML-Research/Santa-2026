"""Hub-lattice synthesis.

Factors starts and targets, builds a small multiply basis (shared powers of
two plus a Pippenger-style product for the exponent matrix, and a one-element
Horner basis), mines short integer relations, set-covers the targets, and
schedules into the register file. A candidate is kept only by the caller when
the referee says it is strictly shorter than the incumbent.
"""
from __future__ import annotations

import math
import random
from collections import Counter
from math import gcd

import numpy as np

from hub_lattice.referee import replay


class RegisterPressure(Exception):
    pass


class Illegal(Exception):
    pass


# --- factoring --------------------------------------------------------------

_FACS: dict[int, Counter] = {}


def is_prime(n: int) -> bool:
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n == p:
            return True
        if n % p == 0:
            return False
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for a in (2, 3, 5, 7, 11, 13, 23):
        if a >= n:
            continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def _pollard(n: int) -> int:
    if n % 2 == 0:
        return 2
    if n % 3 == 0:
        return 3
    y = random.randrange(1, n)
    c = random.randrange(1, n)
    m = 128
    g, r, q = 1, 1, 1
    x = ys = y
    while g == 1:
        x = y
        for _ in range(r):
            y = (y * y + c) % n
        k = 0
        while k < r and g == 1:
            ys = y
            for _ in range(min(m, r - k)):
                y = (y * y + c) % n
                q = (q * abs(x - y)) % n
            g = gcd(q, n)
            k += m
        r *= 2
    if g == n:
        while True:
            ys = (ys * ys + c) % n
            g = gcd(abs(x - ys), n)
            if g > 1:
                break
    return g


def factor(n: int) -> Counter:
    n = int(n)
    hit = _FACS.get(n)
    if hit is not None:
        return hit
    fac: Counter = Counter()
    if n <= 1:
        _FACS[n] = fac
        return fac
    m = n
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47,
              53, 59, 61, 67, 71, 73, 79, 83, 89, 97):
        while m % p == 0:
            fac[p] += 1
            m //= p
    p = 101
    while p * p <= m and p < 20000:
        while m % p == 0:
            fac[p] += 1
            m //= p
        p += 2
    stack = [m]
    while stack:
        x = stack.pop()
        if x == 1:
            continue
        if is_prime(x):
            fac[x] += 1
            continue
        d = x
        tries = 0
        while d == x:
            d = _pollard(x)
            tries += 1
            if tries > 40:
                pp = 20011
                while pp * pp <= x:
                    if x % pp == 0:
                        d = pp
                        break
                    pp += 2
                else:
                    fac[x] += 1
                    x = 1
                    break
        if x == 1:
            continue
        stack.append(d)
        stack.append(x // d)
    _FACS[n] = fac
    return fac


def divisors(fac: Counter) -> list[int]:
    divs = [1]
    for p, e in fac.items():
        extra = []
        for d in divs:
            pp = 1
            for _ in range(e):
                pp *= p
                extra.append(d * pp)
        divs.extend(extra)
    return divs


def bincost(n: int) -> int:
    """Ops in the in-place binary builder, after 1 exists: copy, doubles, adds."""
    if n <= 1:
        return 0
    return n.bit_length() + bin(n).count("1") - 1


# --- register machine -------------------------------------------------------

class Mach:
    def __init__(self, starts: list[int], nreg: int, limit: int):
        self.starts = list(starts)
        self.n = nreg
        self.limit = limit
        self.reg: list[int | None] = list(starts) + [None] * (nreg - len(starts))
        self.pinned: set[int] = set(range(len(starts)))
        self.prog: list[list] = []
        self.peak = len(starts)

    def _peak(self) -> None:
        live = sum(v is not None for v in self.reg)
        if live > self.peak:
            self.peak = live

    def find(self, val: int) -> int | None:
        for i, v in enumerate(self.reg):
            if v == val:
                return i
        return None

    def alloc(self, keep: set[int]) -> int:
        banned = self.pinned | keep
        for i, v in enumerate(self.reg):
            if v is None and i not in self.pinned:
                return i
        for i in range(self.n):
            if i not in banned:
                return i
        raise RegisterPressure()

    def apply(self, op: str, i: int, j: int, d: int) -> int:
        x, y = self.reg[i], self.reg[j]
        if x is None or y is None:
            raise Illegal("undefined")
        if op == "+":
            v = x + y
        elif op == "-":
            v = x - y
        elif op == "*":
            v = x * y
        elif op == "/":
            if y == 0 or x % y:
                raise Illegal("div")
            v = x // y
        else:
            raise Illegal("op")
        if not 0 < v <= self.limit:
            raise Illegal("range")
        self.reg[d] = v
        self.prog.append([op, i, j, d])
        self._peak()
        return v

    def boot(self) -> int:
        have = self.find(1)
        if have is not None:
            self.pinned.add(have)
            return have
        dest = self.alloc(set())
        self.apply("/", 0, 0, dest)
        self.pinned.add(dest)
        return dest

    def build_binary(self, n: int, keep: set[int]) -> int:
        if n <= 0 or n > self.limit:
            raise Illegal("binary range")
        one = self.find(1)
        if one is None:
            raise Illegal("no one")
        dest = self.alloc(keep)
        self.apply("*", one, one, dest)
        for bit in bin(n)[3:]:
            self.apply("+", dest, dest, dest)
            if bit == "1":
                self.apply("+", dest, one, dest)
        return dest

    def ensure(self, n: int, keep: set[int]) -> int:
        hit = self.find(n)
        if hit is not None:
            return hit
        return self.build_binary(n, keep)

    def pin_budget(self, depth: int) -> int:
        free = sum(1 for i in range(self.n) if i not in self.pinned)
        return max(0, free - depth - 2)


def digits_of(t: int, base: int) -> list[int]:
    seq = []
    while t:
        seq.append(t % base)
        t //= base
    return seq[::-1] or [0]


def trie_prefixes_ok(targets: list[int], base: int, limit: int) -> list[list[int]] | None:
    seqs = []
    for t in targets:
        if t <= 0:
            return None
        seq = digits_of(t, base)
        pref = 0
        for d in seq:
            if pref and pref > limit // base:
                return None
            nxt = pref * base + d
            if not 0 < nxt <= limit:
                return None
            pref = nxt
        if pref != t:
            return None
        seqs.append(seq)
    return seqs


def synth_trie(starts: list[int], targets: list[int], limit: int, nreg: int,
               base: int) -> tuple[list, int] | None:
    """Horner trie in `base`.

    Digits are built once, by counting up from 1, and pinned. The leading
    digit register is reused as the depth-0 prefix, so that step costs nothing
    beyond the digit table. Later digits that do not fit are one add away from
    the nearest pinned digit.
    """
    if base < 2:
        return None
    seqs = trie_prefixes_ok(targets, base, limit)
    if not seqs:
        return None
    depth = max(len(s) for s in seqs)
    extra_stack = max(0, depth - 1)
    mach = Mach(starts, nreg, limit)
    try:
        one = mach.boot()
        freq: Counter = Counter(d for seq in seqs for d in seq if d > 0)
        # base register + scratch, on top of starts, 1, and the live path
        room = nreg - len(mach.pinned) - 1 - extra_stack - 2
        if room < 1:
            return None
        wanted = [d for d, _ in freq.most_common() if d > 1 and mach.find(d) is None]
        pin_digits = set(wanted[: max(0, room)])
        # Count from 1 toward each pinned digit. Intermediate counts share one
        # scratch register; only the digits we decided to keep get their own.
        have = {1: one}
        cur_reg, cur_val = one, 1
        scratch: int | None = None
        for d in sorted(pin_digits):
            while cur_val < d:
                nxt = cur_val + 1
                keep = {cur_reg, one}
                if nxt in pin_digits:
                    dest = mach.alloc(keep)
                    mach.apply("+", cur_reg, one, dest)
                    mach.pinned.add(dest)
                    have[nxt] = dest
                else:
                    if scratch is None or cur_reg == scratch:
                        dest = mach.alloc(keep)
                        scratch = dest
                    else:
                        dest = scratch
                    mach.apply("+", cur_reg, one, dest)
                cur_reg, cur_val = dest, nxt
        br = mach.find(base)
        if br is None:
            half = mach.find(base // 2) if base % 2 == 0 else None
            if half is not None:
                br = mach.alloc(set())
                mach.apply("+", half, half, br)
            else:
                br = mach.build_binary(base, set(have.values()))
        mach.pinned.add(br)

        def digit_reg(d: int, keep: set[int]) -> int:
            hit = mach.find(d)
            if hit is not None:
                return hit
            # nearest already-live positive digit, then count across
            best = None
            for i, v in enumerate(mach.reg):
                if v is None or v <= 0 or v >= base:
                    continue
                dist = abs(v - d)
                if best is None or dist < best[0]:
                    best = (dist, i, v)
            if best is None or best[0] > 8:
                return mach.build_binary(d, keep)
            dist, src, val = best
            if val == d:
                return src
            reg = src
            step = 1 if d > val else -1
            op = "+" if step == 1 else "-"
            other = one if step == 1 else None
            for _ in range(dist):
                dest = mach.alloc(keep | {reg, one})
                if step == 1:
                    mach.apply("+", reg, one, dest)
                else:
                    mach.apply("-", reg, one, dest)
                reg = dest
            return reg

        order = sorted(range(len(seqs)), key=lambda i: seqs[i])
        prev_seq: list[int] = []
        stack: list[tuple[int, int]] = []
        for ti in order:
            seq = seqs[ti]
            k = 0
            while k < len(prev_seq) and k < len(seq) and prev_seq[k] == seq[k]:
                k += 1
            stack = stack[:k]
            for d in seq[k:]:
                keep = {r for _, r in stack}
                keep.add(one)
                keep.add(br)
                if not stack:
                    dr = digit_reg(d, keep)
                    stack.append((d, dr))
                    continue
                parent_val, parent_reg = stack[-1]
                dest = mach.alloc(keep | {parent_reg})
                mach.apply("*", parent_reg, br, dest)
                if d:
                    dr = digit_reg(d, keep | {dest, parent_reg})
                    mach.apply("+", dest, dr, dest)
                stack.append((parent_val * base + d, dest))
            if not stack or stack[-1][0] != targets[ti]:
                raise Illegal("trie missed target")
            prev_seq = seq
    except (RegisterPressure, Illegal):
        return None
    return mach.prog, mach.peak


def best_trie(starts, targets, limit, nreg, bases: list[int]) -> tuple[list, int, int] | None:
    best = None
    for b in bases:
        built = synth_trie(starts, targets, limit, nreg, b)
        if not built:
            continue
        prog, peak = built
        if best is None or len(prog) < len(best[0]):
            best = (prog, peak, b)
    return best


# --- relation mining and factor DAG set-cover ------------------------------

def relax_pool(starts: list[int], pool: set[int], limit: int):
    """Shortest 1-op DAG on a pool. Binary cost seeds each prime-like integer
    that is not reached by +, -, *, /. Returns cost, pred.
    pred[v] is ('bin',) or (op, a, b).
    """
    inf = 10 ** 9
    cost = {s: 0 for s in starts}
    pred: dict[int, tuple] = {}
    import heapq
    pq: list[tuple[int, int]] = []
    for s in starts:
        heapq.heappush(pq, (0, s))
    # 1 is a one-op quotient of any start
    if starts and 1 in pool and 1 not in cost:
        cost[1] = 1
        pred[1] = ("/", starts[0], starts[0])
        heapq.heappush(pq, (1, 1))
    # seed every pool integer with an in-place binary chain from 1
    for v in pool:
        if v in cost:
            continue
        bc = bincost(v) + (0 if 1 in cost or v == 1 else 1)
        # +1 if 1 itself must be created and isn't already counted
        if 1 not in starts and v != 1:
            bc = bincost(v) + 1
        elif v == 1 and 1 not in starts:
            bc = 1
        else:
            bc = bincost(v)
        cost[v] = bc
        pred[v] = ("bin",)
        heapq.heappush(pq, (bc, v))
    done: set[int] = set()
    while pq:
        c, v = heapq.heappop(pq)
        if v in done or c != cost.get(v, inf):
            continue
        done.add(v)
        for w in list(done):
            cw = cost[w]
            base = c + cw + 1
            if base >= inf:
                continue
            pairs = ((v, w),) if v == w else ((v, w),)
            for a, b in pairs:
                cands = []
                if a + b <= limit:
                    cands.append(("+", a + b, a, b))
                if a > b and a - b <= limit:
                    cands.append(("-", a - b, a, b))
                if b > a and b - a <= limit:
                    cands.append(("-", b - a, b, a))
                prod = a * b
                if prod <= limit:
                    cands.append(("*", prod, a, b))
                if b != 0 and a % b == 0:
                    cands.append(("/", a // b, a, b))
                if a != 0 and b % a == 0 and a != b:
                    cands.append(("/", b // a, b, a))
                for op, res, x, y in cands:
                    if res not in pool or res <= 0:
                        continue
                    if base < cost.get(res, inf):
                        cost[res] = base
                        pred[res] = (op, x, y)
                        heapq.heappush(pq, (base, res))
    return cost, pred


def closure_ops(starts: list[int], targets: list[int], pred: dict, pool: set[int]) -> int | None:
    """Operation count of the predecessor closure, with powers of two shared
    across binary nodes.
    """
    need: set[int] = set()
    stack = list(targets)
    while stack:
        v = stack.pop()
        if v in need or v in starts:
            continue
        need.add(v)
        p = pred.get(v)
        if not p:
            return None
        if p[0] == "bin":
            continue
        stack.append(p[1])
        stack.append(p[2])
    if any(v not in pred and v not in starts for v in targets):
        return None
    binaries = [v for v in need if pred.get(v, ("",))[0] == "bin"]
    ops = 0
    if binaries:
        # Shared doubling chain from 1. Make 1 only when no start is 1 and the
        # closure does not already pay for a one-op construction of 1.
        one_is_op = 1 in need and pred.get(1, ("bin",))[0] != "bin"
        if 1 not in starts and not one_is_op:
            ops += 1
        mb = max(v.bit_length() for v in binaries)
        ops += max(0, mb - 1)
        for v in binaries:
            if v <= 1 or v & (v - 1) == 0:
                continue
            ops += bin(v).count("1") - 1
    for v in need:
        p = pred.get(v)
        if p and p[0] != "bin":
            ops += 1
    return ops


def mine_relations(starts: list[int], targets: list[int], limit: int, pool: set[int]):
    """Exact 1-op and 2-op forms. Returns a list of descriptions."""
    pset = set(pool)
    small = [v for v in pool if v.bit_length() <= 16 and v > 0]
    if len(small) > 80:
        small = sorted(small)[:80]
    hits = []
    tgt = set(targets)
    for t in targets:
        # 1-op against the pool
        for a in small:
            b = t - a
            if b in pset and b != a:
                hits.append((1, t, f"{t}={b}+{a}"))
                break
            if a and t % a == 0 and (t // a) in pset:
                hits.append((1, t, f"{t}={t // a}*{a}"))
                break
            if t + a <= limit and (t + a) in pset:
                hits.append((1, t, f"{t}={t + a}-{a}"))
                break
        if t % 2 == 0 and (t // 2) in pset:
            hits.append((1, t, f"{t}=2*{(t // 2)}"))
    # 2-op: t = a*b ± c with c small, a*b in range, a and b in pool
    # Cap a to small divisors so this stays inside the time budget.
    for t in targets:
        for c in small[:40]:
            for sign, prod in ((1, t - c), (-1, t + c)):
                if prod <= 1 or prod > limit:
                    continue
                # require prod's factors already known: skip factoring here,
                # test small a only
                for a in small[:40]:
                    if a and prod % a == 0:
                        b = prod // a
                        if b in pset and b <= limit:
                            op = "+" if sign == 1 else "-"
                            hits.append((2, t, f"{t}={a}*{b}{op}{c}"))
                            break
    # target-target exact differences / sums already covered when both in pool
    # Record a few target-only identities for the note.
    idents = []
    ts = list(targets)
    tset = set(ts)
    for i, a in enumerate(ts):
        for b in ts[i + 1:]:
            if a + b in tset and a + b <= limit:
                idents.append(f"{a + b}={a}+{b}")
            d = abs(a - b)
            if d in tset:
                idents.append(f"diff {a},{b}->{d}")
    return hits, idents


def lll_relation(targets: list[int]) -> dict:
    """Pure-numpy LLL integer relation. Residual 0 would be an exact dependence."""
    ts = list(dict.fromkeys(targets))
    n = len(ts)
    if n < 2:
        return {"residual_bits": None, "max_coeff": None, "nnz": None, "dot": None}
    a = np.zeros((n, n + 1))
    for i, t in enumerate(ts):
        a[i, i] = 1.0
        a[i, n] = float(t) / float(2 ** 40)
    basis = _lll(a)
    best = None
    for row in basis:
        coeffs = [int(round(x)) for x in row[:n]]
        if all(c == 0 for c in coeffs):
            continue
        dot = sum(c * t for c, t in zip(coeffs, ts))
        mx = max(abs(c) for c in coeffs)
        nnz = sum(c != 0 for c in coeffs)
        # discard the junk tail of float LLL
        if mx > 20:
            continue
        bits = 0 if dot == 0 else abs(dot).bit_length()
        rec = {"residual_bits": bits, "max_coeff": mx, "nnz": nnz, "dot": dot,
               "coeffs": coeffs}
        if best is None or (bits, mx, -nnz) < (best["residual_bits"], best["max_coeff"], -best["nnz"]):
            best = rec
    return best or {"residual_bits": None, "max_coeff": None, "nnz": None, "dot": None}


def _lll(b: np.ndarray, delta: float = 0.75) -> np.ndarray:
    b = b.copy()
    n = b.shape[0]

    def gs(mat):
        bs = mat.copy()
        mu = np.zeros((n, n))
        for i in range(n):
            bs[i] = mat[i]
            for j in range(i):
                den = float(np.dot(bs[j], bs[j]))
                mu[i, j] = float(np.dot(mat[i], bs[j]) / den) if den else 0.0
                bs[i] = bs[i] - mu[i, j] * bs[j]
        return bs, mu

    k = 1
    while k < n:
        bs, mu = gs(b)
        for j in range(k - 1, -1, -1):
            q = int(round(mu[k, j]))
            if q:
                b[k] = b[k] - q * b[j]
        bs, mu = gs(b)
        left = float(np.dot(bs[k], bs[k]))
        right = (delta - mu[k, k - 1] ** 2) * float(np.dot(bs[k - 1], bs[k - 1]))
        if left + 1e-9 >= right:
            k += 1
        else:
            b[[k, k - 1]] = b[[k - 1, k]]
            k = max(k - 1, 1)
    return b


def exact_near_relation(targets: list[int]) -> dict:
    """Closest exact integer combination with small coefficients.

    Pair sums with coefficients in -4..4, then consecutive gaps between those
    sums, give the nearest 2-term and 4-term relations. Triple sums with
    coefficients in -2..2 cover 3-term forms. Residual 0 is an identity.
    """
    ts = list(dict.fromkeys(targets))
    sums: list[tuple[int, str]] = []
    best_abs = None
    best_desc = None

    def consider(dot: int, desc: str) -> None:
        nonlocal best_abs, best_desc
        ad = abs(dot)
        if best_abs is None or ad < best_abs:
            best_abs = ad
            best_desc = desc

    n = len(ts)
    for i in range(n):
        for j in range(i + 1, n):
            for a in range(-4, 5):
                if a == 0:
                    continue
                for b in range(-4, 5):
                    if b == 0:
                        continue
                    dot = a * ts[i] + b * ts[j]
                    sums.append((dot, f"{a}*t{i}{b:+d}*t{j}"))
                    consider(dot, sums[-1][1])
    sums.sort()
    for (d1, s1), (d2, s2) in zip(sums, sums[1:]):
        consider(d2 - d1, f"({s2})-({s1})")
    # triples, tighter coefficients
    if n <= 40:
        for i in range(n):
            for j in range(i + 1, n):
                for k in range(j + 1, n):
                    for a in range(-2, 3):
                        if a == 0:
                            continue
                        for b in range(-2, 3):
                            if b == 0:
                                continue
                            for c in range(-2, 3):
                                if c == 0:
                                    continue
                                consider(a * ts[i] + b * ts[j] + c * ts[k],
                                         f"{a}*t{i}{b:+d}*t{j}{c:+d}*t{k}")
    bits = None if best_abs is None else (0 if best_abs == 0 else best_abs.bit_length())
    return {"residual": best_abs, "residual_bits": bits, "form": best_desc}


def best_convergent_residual(targets: list[int], qmax: int = 64) -> dict:
    ts = sorted(set(targets))
    best = None
    n = len(ts)
    for i in range(n):
        a = ts[i]
        for j in range(i + 1, n):
            b = ts[j]
            for s in range(1, qmax + 1):
                num = s * b
                r = num // a
                for rr in (r, r + 1):
                    if not 1 <= rr <= qmax:
                        continue
                    resid = abs(s * b - rr * a)
                    if best is None or resid < best[0]:
                        best = (resid, s, rr)
    if best is None:
        return {"residual_bits": None}
    return {"residual_bits": best[0].bit_length() if best[0] else 0,
            "residual": best[0], "mult": (best[1], best[2])}


def hidden_base_support(targets: list[int], qmax: int = 64, rmax: int = 1 << 16) -> dict:
    """Continued-fraction / gcd hub probe. Reports the best support inside rmax
    and the closest pair residual outside it.
    """
    ts = sorted(set(targets))
    # Reuse convergent residual as the 'almost' figure, and count how many
    # targets a single B explains at this rmax. Candidates: gcd and a few
    # convergent B's, capped.
    cands = set()
    n = len(ts)
    for i in range(n):
        for j in range(i + 1, n):
            a, b = ts[i], ts[j]
            g = gcd(a, b)
            if g.bit_length() >= 12 and g != a:
                cands.add(g)
            # one convergent-style B from the best small multiplier
            for s in (2, 3, 4, 5, 8, 16, 32):
                if s > qmax:
                    break
                bb = b // s
                if bb >= 2:
                    cands.add(bb)
            if len(cands) > 400:
                break
        if len(cands) > 400:
            break
    best = {"support": 0, "B_bits": None, "max_r_bits": None, "max_k": None}
    for B in cands:
        if B <= 1:
            continue
        sup = 0
        max_r = 0
        max_k = 0
        for t in ts:
            k = (t + B // 2) // B
            if k < 1 or k > 4096:
                continue
            r = abs(t - k * B)
            if r <= min(rmax, max(64, B >> 8)):
                sup += 1
                max_r = max(max_r, r)
                max_k = max(max_k, k)
        if sup > best["support"]:
            best = {"support": sup, "B_bits": B.bit_length(),
                    "max_r_bits": max_r.bit_length() if max_r else 0,
                    "max_k": max_k}
    return best


def factor_dag_length(starts: list[int], targets: list[int], limit: int) -> dict:
    facs = {t: factor(t) for t in targets}
    for s in starts:
        factor(s)
    pool: set[int] = set(starts) | set(targets) | {1}
    for t in targets:
        for d in divisors(facs[t]):
            if d <= limit:
                pool.add(d)
        for c in list(starts) + list(range(1, 17)):
            if t > c:
                for d in divisors(factor(t - c)):
                    if d <= limit:
                        pool.add(d)
    # cap the pool: keep starts, targets, 1, and the smallest divisors
    if len(pool) > 350:
        must = set(starts) | set(targets) | {1}
        rest = sorted(pool - must)
        pool = must | set(rest[: 350 - len(must)])
    cost, pred = relax_pool(starts, pool, limit)
    ops = closure_ops(starts, targets, pred, pool)
    hits, idents = mine_relations(starts, targets, limit, pool)
    # recipes that derive a target from other targets or starts in 1 op
    direct = [h for h in hits if h[0] == 1]
    return {"dag_ops": ops, "pool": len(pool), "exact_forms": len(hits),
            "direct": direct[:6], "idents": idents[:6], "pred_ok": ops is not None}


def diff_basis_estimate(targets: list[int]) -> dict:
    """Spanning tree of target differences, costed as a shared power-of-two chain
    on the prime basis of those differences (unlimited registers).
    """
    ts = sorted(set(targets))
    edges = []
    for i in range(len(ts)):
        for j in range(i + 1, len(ts)):
            d = ts[j] - ts[i]
            fac = factor(d)
            lp = max(fac) if fac else 1
            edges.append((lp.bit_length(), d.bit_length(), d, i, j, fac))
    edges.sort(key=lambda e: (e[0], e[1]))
    parent = list(range(len(ts)))

    def find(a: int) -> int:
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    mst = []
    primes: Counter = Counter()
    for e in edges:
        a, b = find(e[3]), find(e[4])
        if a != b:
            parent[a] = b
            mst.append(e)
            primes.update(e[5].keys())
            if len(mst) == len(ts) - 1:
                break
    if not mst:
        return {"ops": None}
    mb = max(p.bit_length() for p in primes)
    ops = 1 + max(0, mb - 1)
    for p in primes:
        if p & (p - 1):
            ops += bin(p).count("1") - 1
    # multiply primes into each difference, then add along the tree,
    # plus a binary root target
    for e in mst:
        ops += sum(e[5].values())  # accumulate exponents
    ops += len(mst)  # add diff to parent target
    root = min(ts)
    ops += bincost(root) + 1
    return {"ops": ops, "primes": len(primes),
            "max_lpf_bits": max(e[0] for e in mst),
            "edges": len(mst)}


def synthesize(starts: list[int], targets: list[int], limit: int, nreg: int) -> dict:
    bases = list(range(2, 49))
    for s in starts:
        if 2 <= s <= 10 ** 6:
            bases.append(s)
    bases = sorted(set(bases))
    trie = best_trie(starts, targets, limit, nreg, bases)
    prog = trie[0] if trie else None
    peak = trie[1] if trie else None
    base = trie[2] if trie else None
    valid = False
    if prog is not None:
        try:
            replay(tuple(starts), frozenset(targets), limit, nreg, prog)
            valid = True
        except ValueError:
            valid = False
            prog = None
    return {
        "program": prog,
        "length": len(prog) if prog else None,
        "peak": peak,
        "base": base,
        "referee": valid,
    }
