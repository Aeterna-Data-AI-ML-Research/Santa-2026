"""Run and verify the Santa 2026 multi-target reconstruction search."""
import argparse
import csv
import json
from pathlib import Path
import random
import subprocess
from tempfile import TemporaryDirectory

from optimize import load_programs, load_puzzles, read_search_output, replay, write_submission


def value_recipes(puzzle, program, values):
    """Recover the first legal recipe for each value in a replayed program."""
    registers = list(puzzle.starts) + [None] * (puzzle.registers - len(puzzle.starts))
    seen = set(puzzle.starts)
    recipes = []
    for (op, a, b, dest), value in zip(program, values[len(puzzle.starts):], strict=True):
        if value not in seen:
            recipes.append((op, registers[a], registers[b], value))
            seen.add(value)
        registers[dest] = value
    return recipes


def choose_puzzles(puzzles, baseline, sample, ids_file, seed):
    if ids_file:
        return list(dict.fromkeys(ids_file.read_text(encoding="utf-8").split()))
    order = sorted(puzzles, key=lambda key: len(baseline[key][0][0]))
    if not sample or sample >= len(order):
        return order
    randomizer = random.Random(seed)
    return [randomizer.choice(order[i * len(order) // sample:(i+1) * len(order) // sample])
            for i in range(sample)]


def write_engine_input(path, puzzles, baseline, donors, ids, max_extra):
    with path.open("w", encoding="utf-8") as handle:
        for key in ids:
            puzzle = puzzles[key]
            base, values, _ = baseline[key][0]
            first = value_recipes(puzzle, base, values)
            options = [first]
            seen = {frozenset(first)}
            for program, values, _ in donors.get(key, ()):
                if len(program) > len(base) + max_extra:
                    continue
                candidate = value_recipes(puzzle, program, values)
                signature = frozenset(candidate)
                if signature not in seen:
                    options.append(candidate)
                    seen.add(signature)
                if len(options) >= 9:
                    break
            print(key, puzzle.limit, puzzle.registers, len(puzzle.starts), len(puzzle.targets),
                  len(options), *puzzle.starts, *sorted(puzzle.targets), file=handle)
            for program in options:
                print(len(program), file=handle)
                for instruction in program:
                    print(*instruction, file=handle)


def save_archive(raw_path, output_path, puzzles):
    with raw_path.open(encoding="utf-8") as raw, output_path.open("x", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(("id", "program", "source"))
        while header := raw.readline():
            key, count = header.split()
            program = []
            for _ in range(int(count)):
                op, a, b, dest = raw.readline().split()
                program.append([op, int(a), int(b), int(dest)])
            replay(puzzles[key], program)
            writer.writerow((key, json.dumps(program, separators=(",", ":")), "multi-target reconstruction"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("puzzles", type=Path)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("--bank", type=Path, action="append", default=[])
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--ids-file", type=Path)
    parser.add_argument("--sample", type=int, default=0)
    parser.add_argument("--trials", type=int, default=16)
    parser.add_argument("--workers", type=int, default=7)
    parser.add_argument("--seed", type=int, default=20261213)
    parser.add_argument("--min-novel", type=int, default=4)
    parser.add_argument("--archive", type=Path,
                        help="write verified alternative programs for another selection pass")
    parser.add_argument("--max-extra", type=int, default=8)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--joint-hubs", action="store_true",
                      help="search for shared affine hubs after removing a large target block")
    mode.add_argument("--factor-hubs", action="store_true",
                      help="factor shifted targets and rebuild blocks around repeated factors")
    parser.add_argument("-o", "--output", type=Path, required=True)
    args = parser.parse_args()

    puzzles = load_puzzles(args.puzzles)
    baseline = load_programs(args.baseline, puzzles)
    search_ids = choose_puzzles(puzzles, baseline, args.sample, args.ids_file, args.seed)
    donors = {}
    for path in args.bank:
        for key, rows in load_programs(path, puzzles, multiple=True).items():
            donors.setdefault(key, []).extend(rows)
    selected = {key: rows[0] for key, rows in baseline.items()}
    with TemporaryDirectory(prefix="santa-regrow-") as folder:
        input_path = Path(folder) / "input"
        output_path = Path(folder) / "output"
        archive_path = Path(folder) / "archive"
        write_engine_input(input_path, puzzles, baseline, donors, search_ids, args.max_extra)
        command = [str(args.engine.resolve()), str(input_path), str(output_path),
                   str(args.trials), str(args.workers), str(args.seed), str(args.min_novel)]
        if args.archive:
            command.append(str(archive_path))
        elif args.joint_hubs or args.factor_hubs:
            command.append("-")
        if args.joint_hubs:
            command.append("--joint-hubs")
        if args.factor_hubs:
            command.append("--factor-hubs")
        try:
            subprocess.run(command, check=True)
        except KeyboardInterrupt:
            print("Search interrupted. Verifying completed candidates.")
        if output_path.is_file():
            read_search_output(output_path, puzzles, selected)
        if args.archive and archive_path.is_file():
            save_archive(archive_path, args.archive, puzzles)

    write_submission(args.output, {key: row[0] for key, row in selected.items()})
    verified = load_programs(args.output, puzzles)
    savings = {key: len(baseline[key][0][0]) - len(rows[0][0]) for key, rows in verified.items()}
    score = sum(len(rows[0][0]) for rows in verified.values())
    print(f"Score {score:,} across {len(verified):,} verified puzzles. "
          f"Saved {sum(savings.values()):,} across {sum(s > 0 for s in savings.values())} puzzles.")
    print(" ".join(f"{key}={saving}" for key, saving in savings.items() if saving))


if __name__ == "__main__":
    main()
