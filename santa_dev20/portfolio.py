"""Verify a complete submission using the notebook's independent calculator."""

import csv
import io
import json

from benchmark import ElfVM, read_puzzles


SCORED_IDS = tuple(f"scored_{number:04d}" for number in range(1, 1001))


def verify_portfolio(data_path, contents, expected_score):
    puzzles = read_puzzles(data_path, SCORED_IDS)
    csv.field_size_limit(131_072)
    text = io.StringIO(contents.decode("utf-8"), newline="")
    rows = csv.reader(text, strict=True)
    if next(rows, None) != ["id", "program"]:
        raise ValueError("Expected the id,program header")
    seen = set()
    score = 0
    for key, cell in rows:
        if key not in puzzles or key in seen:
            raise ValueError(f"Unexpected or duplicate puzzle ID {key!r}")
        if len(cell.encode("utf-8")) > 131_072:
            raise ValueError(f"{key}: encoded program exceeds the byte limit")
        program = json.loads(cell)
        if not isinstance(program, list):
            raise ValueError(f"{key}: programs must be JSON arrays")
        ElfVM.verify(puzzles[key], program)
        seen.add(key)
        score += len(program)
    if seen != set(puzzles) or score != expected_score:
        raise ValueError(f"Expected all 1,000 puzzles and {expected_score:,} instructions. "
                         f"Found {len(seen):,} puzzles and {score:,} instructions.")
    return score
