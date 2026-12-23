"""Replay, combine and search Santa 2026 submissions with exact integer arithmetic."""
import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


MAX_PROGRAM_BYTES = 131072
csv.field_size_limit(MAX_PROGRAM_BYTES)


@dataclass(frozen=True)
class Puzzle:
    starts: tuple
    targets: frozenset
    limit: int
    registers: int


def load_puzzles(path):
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return {
            row["id"]: Puzzle(tuple(json.loads(row["starting_values"])),
                              frozenset(json.loads(row["targets"])),
                              int(row["value_limit"]), int(row["registers"]))
            for row in csv.DictReader(handle)
        }


def replay(puzzle, program, keep_values=False):
    if not isinstance(program, list) or len(program) > 4096:
        raise ValueError("invalid program length or type")
    registers = list(puzzle.starts) + [None] * (puzzle.registers - len(puzzle.starts))
    seen = set(puzzle.starts)
    history = list(puzzle.starts) if keep_values else None
    for step, instruction in enumerate(program):
        if not isinstance(instruction, list) or len(instruction) != 4:
            raise ValueError(f"malformed instruction at step {step}")
        op, a, b, dest = instruction
        if any(type(i) is not int or not 0 <= i < len(registers) for i in (a, b, dest)):
            raise ValueError(f"register out of range at step {step}")
        x, y = registers[a], registers[b]
        if x is None or y is None:
            raise ValueError(f"undefined register at step {step}")
        if op == "+":
            value = x + y
        elif op == "-":
            value = x - y
        elif op == "*":
            value = x * y
        elif op == "/" and x % y == 0:
            value = x // y
        else:
            raise ValueError(f"illegal operation at step {step}")
        if not 0 < value <= puzzle.limit:
            raise ValueError(f"illegal value at step {step}")
        registers[dest] = value
        seen.add(value)
        if history is not None:
            history.append(value)
    if not puzzle.targets <= seen:
        raise ValueError(f"missing {len(puzzle.targets - seen)} targets")
    return history


def load_programs(path, puzzles, multiple=False):
    programs = defaultdict(list)
    with path.open(newline="", encoding="utf-8-sig") as handle:
        rows = csv.DictReader(handle)
        if not multiple and rows.fieldnames != ["id", "program"]:
            raise ValueError(f"{path}: expected id,program")
        for row in rows:
            key, cell = row["id"], row["program"]
            if key not in puzzles or (not multiple and key in programs):
                raise ValueError(f"{path}: unexpected or duplicate id {key}")
            if cell is None or len(cell.encode("utf-8")) > MAX_PROGRAM_BYTES:
                raise ValueError(f"{path}: {key} exceeds the byte limit")
            try:
                program = json.loads(cell)
                values = replay(puzzles[key], program, keep_values=True)
            except ValueError as error:
                raise ValueError(f"{path}: {key}: {error}") from error
            programs[key].append((program, values, row.get("source") or str(path)))
    if not multiple and programs.keys() != puzzles.keys():
        raise ValueError(f"{path}: missing puzzle IDs")
    return programs


def write_submission(path, programs):
    with path.open("x", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(("id", "program"))
        for key, program in programs.items():
            writer.writerow((key, json.dumps(program, separators=(",", ":"))))


def write_search_input(path, puzzles, best, donors, max_excess):
    with path.open("w", encoding="utf-8") as handle:
        for key, puzzle in puzzles.items():
            program, history, _ = best[key]
            first = list(dict.fromkeys(history))
            donor_sets = {frozenset(first)}
            extras = []
            for candidate, values, _ in donors[key]:
                if len(candidate) > len(program) + max_excess:
                    continue
                value_set = frozenset(values)
                if value_set not in donor_sets:
                    extras.extend(values)
                    donor_sets.add(value_set)
            values = list(dict.fromkeys(first + extras))
            print(key, puzzle.limit, puzzle.registers, len(program),
                  len(puzzle.starts), len(puzzle.targets), len(first), len(values), file=handle)
            print(*puzzle.starts, *sorted(puzzle.targets), *values, file=handle)


def read_search_output(path, puzzles, selected):
    with path.open(encoding="utf-8") as handle:
        while header := handle.readline():
            key, size = header.split()
            program = []
            for _ in range(int(size)):
                op, a, b, dest = handle.readline().split()
                program.append([op, int(a), int(b), int(dest)])
            replay(puzzles[key], program)
            if len(program) < len(selected[key][0]):
                selected[key] = (program, None, "local search")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("puzzles", type=Path)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("-c", "--candidate", type=Path, action="append", default=[])
    parser.add_argument("--bank", type=Path, action="append", default=[])
    parser.add_argument("--engine", type=Path)
    parser.add_argument("--trials", type=int, default=0)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--hubs", type=int, default=32)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--max-excess", type=int, default=3,
                        help="retain donor programs up to this many steps longer than the best")
    parser.add_argument("--ids-file", type=Path, help="search only these puzzle IDs, one per line")
    parser.add_argument("-o", "--output", type=Path, required=True)
    args = parser.parse_args()

    puzzles = load_puzzles(args.puzzles)
    search_puzzles = puzzles
    if args.ids_file:
        ids = args.ids_file.read_text(encoding="utf-8").split()
        unknown = set(ids) - puzzles.keys()
        if unknown:
            parser.error("unknown puzzle IDs: " + ", ".join(sorted(unknown)))
        search_puzzles = {key: puzzles[key] for key in ids}
    if min(args.trials, args.hubs, args.max_excess) < 0 or args.workers < 1:
        parser.error("trials, hubs and max-excess must be nonnegative, with at least one worker")

    donors = load_programs(args.baseline, puzzles)
    baseline = {key: rows[0][0] for key, rows in donors.items()}
    for path in args.candidate + args.bank:
        for key, rows in load_programs(path, puzzles, multiple=path in args.bank).items():
            donors[key].extend(rows)
    selected = {key: min(donors[key], key=lambda row: len(row[0])) for key in puzzles}
    for key, puzzle in puzzles.items():
        if puzzle.targets <= set(puzzle.starts):
            selected[key] = ([], puzzle.starts, "initial targets")
    merged = sum(len(row[0]) for row in selected.values())
    if args.engine:
        with TemporaryDirectory(prefix="santa-search-") as temporary:
            inputs = Path(temporary) / "input.txt"
            outputs = Path(temporary) / "output.txt"
            write_search_input(inputs, search_puzzles, selected, donors, args.max_excess)
            subprocess.run([str(args.engine.resolve()), str(inputs), str(outputs),
                            str(args.trials), str(args.workers), str(args.hubs), str(args.seed)],
                           check=True)
            read_search_output(outputs, puzzles, selected)
    write_submission(args.output, {key: row[0] for key, row in selected.items()})

    verified = load_programs(args.output, puzzles)
    score = sum(len(rows[0][0]) for rows in verified.values())
    old_score = sum(map(len, baseline.values()))
    gains = {key: len(baseline[key]) - len(rows[0][0]) for key, rows in verified.items()}
    print(f"Verified {len(puzzles)} puzzles. Baseline {old_score:,}, merge {merged:,}, final {score:,}.")
    print(f"Saved {old_score - score:,} instructions across {sum(gain > 0 for gain in gains.values())} puzzles.")
    print("Sources for shorter programs:", dict(Counter(selected[key][2] for key, gain in gains.items() if gain)))
    print("Per-puzzle savings:", ", ".join(f"{key}={gain}" for key, gain in gains.items() if gain))


if __name__ == "__main__":
    main()
