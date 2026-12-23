"""Puzzle model and the exact referee.

Everything that decides whether a program is legal lives here, so every search
component can be checked against one independent implementation.
"""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path

Instruction = list  # [op, a, b, dest]


@dataclass(frozen=True)
class Puzzle:
    id: str
    starts: tuple[int, ...]
    targets: frozenset[int]
    limit: int
    registers: int

    @property
    def start_set(self) -> frozenset[int]:
        return frozenset(self.starts)


def load_puzzles(path: str | Path) -> dict[str, Puzzle]:
    with open(path, newline="", encoding="utf-8-sig") as handle:
        return {
            row["id"]: Puzzle(row["id"], tuple(json.loads(row["starting_values"])),
                              frozenset(json.loads(row["targets"])),
                              int(row["value_limit"]), int(row["registers"]))
            for row in csv.DictReader(handle)
        }


def load_puzzle(path: str | Path, pid: str) -> Puzzle:
    return load_puzzles(path)[pid]


def apply_op(op: str, x: int, y: int, limit: int) -> int | None:
    """Result of one instruction, or None when it is illegal."""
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


def replay(p: Puzzle, program: list[Instruction]) -> list[int]:
    """Execute a program exactly; raise ValueError if anything is illegal.

    Returns the values produced, in order.
    """
    if not isinstance(program, list) or len(program) > 4096:
        raise ValueError("invalid program")
    regs: list[int | None] = list(p.starts) + [None] * (p.registers - len(p.starts))
    seen = set(p.starts)
    out = []
    for step, ins in enumerate(program):
        if not isinstance(ins, (list, tuple)) or len(ins) != 4:
            raise ValueError(f"malformed instruction {step}")
        op, a, b, d = ins
        if any(type(i) is not int or not 0 <= i < p.registers for i in (a, b, d)):
            raise ValueError(f"bad register at {step}")
        x, y = regs[a], regs[b]
        if x is None or y is None:
            raise ValueError(f"undefined register at {step}")
        v = apply_op(op, x, y, p.limit)
        if v is None:
            raise ValueError(f"illegal operation at {step}: {x}{op}{y}")
        regs[d] = v
        seen.add(v)
        out.append(v)
    missing = p.targets - seen
    if missing:
        raise ValueError(f"{len(missing)} targets missing")
    return out


def is_valid(p: Puzzle, program: list[Instruction]) -> bool:
    try:
        replay(p, program)
        return True
    except ValueError:
        return False
