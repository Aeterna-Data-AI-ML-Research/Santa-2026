"""Exact competition referee for hub-lattice programs.

Rules matched to the Santa 2026 calculator:
program is a list of [op, i, j, d], op in {+,-,*,/};
register indices in [0, registers); reads must be defined;
every produced value in [1, value_limit]; division only when exact;
every target must appear. Shorter length wins.
"""
from __future__ import annotations

Instruction = list


def apply_op(op: str, x: int, y: int, limit: int) -> int | None:
    if op == "+":
        v = x + y
    elif op == "-":
        v = x - y
    elif op == "*":
        v = x * y
    elif op == "/":
        if y == 0 or x % y:
            return None
        v = x // y
    else:
        return None
    return v if 0 < v <= limit else None


def replay(starts: tuple[int, ...], targets: frozenset[int], limit: int,
           registers: int, program: list[Instruction]) -> list[int]:
    if not isinstance(program, list) or len(program) > 4096:
        raise ValueError("invalid program")
    if registers < len(starts):
        raise ValueError("register file smaller than the starts")
    regs: list[int | None] = list(starts) + [None] * (registers - len(starts))
    seen = set(starts)
    out: list[int] = []
    for step, ins in enumerate(program):
        if not isinstance(ins, (list, tuple)) or len(ins) != 4:
            raise ValueError(f"malformed instruction {step}")
        op, a, b, d = ins
        if any(type(i) is not int or not 0 <= i < registers for i in (a, b, d)):
            raise ValueError(f"bad register at {step}")
        x, y = regs[a], regs[b]
        if x is None or y is None:
            raise ValueError(f"undefined register at {step}")
        v = apply_op(op, x, y, limit)
        if v is None:
            raise ValueError(f"illegal operation at {step}: {x}{op}{y}")
        regs[d] = v
        seen.add(v)
        out.append(v)
    missing = targets - seen
    if missing:
        raise ValueError(f"{len(missing)} targets missing")
    return out


def is_valid(starts, targets, limit, registers, program) -> bool:
    try:
        replay(starts, targets, limit, registers, program)
        return True
    except ValueError:
        return False
