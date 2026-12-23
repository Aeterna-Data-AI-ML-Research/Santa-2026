"""Correctness tests: the search may be heuristic, the referee and invariants may not."""
import random
from pathlib import Path

import pytest

from elfsearch.core import Puzzle, apply_op, load_puzzle, replay
from elfsearch.construct import greedy_construct
from elfsearch.planted import make_planted
from elfsearch.schedule import to_program
from elfsearch.valueset import ValueSet

ROOT = Path(__file__).resolve().parents[1]
TINY = Puzzle("tiny", (3, 5), frozenset({8, 15, 23, 120}), 10**6, 48)


def brute_triples(vs: ValueSet) -> set:
    """Recompute every triple from scratch for comparison with the index."""
    out, V = set(), vs.vals
    for a in V:
        for b in V:
            for op in "+-*/":
                c = apply_op(op, a, b, vs.limit)
                if c is None or c not in V or c in (a, b):
                    continue
                if op in "+*":
                    a2, b2 = min(a, b), max(a, b)
                else:
                    a2, b2 = a, b
                out.add((c, op, a2, b2))
    return out


def test_replay_rejects_illegal():
    with pytest.raises(ValueError):
        replay(TINY, [["-", 0, 1, 2]])  # 3 - 5 < 0
    with pytest.raises(ValueError):
        replay(TINY, [["/", 1, 0, 2]])  # 5 / 3 not exact
    with pytest.raises(ValueError):
        replay(TINY, [["+", 0, 1, 2]])  # targets missing


def test_triple_index_matches_bruteforce_under_random_edits():
    rng = random.Random(7)
    vs = ValueSet(TINY)
    pool = [1, 2, 8, 15, 16, 23, 24, 30, 45, 120, 7, 105, 40, 13]
    for _ in range(300):
        v = rng.choice(pool)
        if v in vs.vals and rng.random() < 0.5:
            vs.remove(v)
        else:
            vs.add(v)
        assert vs.tri == brute_triples(vs)


def test_constructor_and_scheduler_on_tiny():
    vs = greedy_construct(TINY, seed=1)
    prog = to_program(vs)
    assert prog is not None
    replay(TINY, prog)
    assert len(prog) <= vs.cost()


def test_real_puzzle_program_replays():
    p = load_puzzle(ROOT / "puzzles.csv", "scored_0345")
    vs = greedy_construct(p, seed=0, pool_cap=12)
    prog = to_program(vs)
    assert prog is not None
    replay(p, prog)


def test_planted_instance_has_valid_witness():
    base = load_puzzle(ROOT / "puzzles.csv", "scored_0345")
    inst = make_planted(base, seed=3)
    replay(inst.puzzle, inst.witness)
    assert len(inst.puzzle.targets) == len(base.targets)


def test_local_search_moves_keep_invariants():
    """Every move keeps V closed; rejected moves restore V exactly; delta is exact."""
    from elfsearch.search import LocalSearch
    p = load_puzzle(ROOT / "puzzles.csv", "scored_0345")
    vs = greedy_construct(p, seed=5, pool_cap=20, width=24)
    rng = random.Random(3)
    ls = LocalSearch(p, vs.vals, rng, track_pairs=True)
    for _ in range(150):
        move = rng.choice(["walk", "repair", "reroute"])
        snap = set(ls.vs.vals)
        d = getattr(ls, "move_" + move)(0.35)
        assert ls.vs.is_closed() and p.targets <= ls.vs.vals
        if d is None:
            assert ls.vs.vals == snap
        else:
            assert ls.vs.cost() - len(snap - p.start_set) == d
