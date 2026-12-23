"""Audit a fixed experiment that rebuilds groups of Santa 2026 targets."""
import argparse
import csv
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import time

from benchmark import ElfVM, compile_engine, read_puzzles


HUB_IDS = (
    "scored_0747", "scored_0633", "scored_0580", "scored_0939", "scored_0993",
    "scored_0198", "scored_0254", "scored_0524", "scored_0590", "scored_0402",
)


def read_hub_fixture(path, puzzles):
    found = {}
    with Path(path).open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            key = row["id"]
            if key not in puzzles:
                continue
            if key in found:
                raise ValueError(f"{key}: duplicate anchor program")
            program = json.loads(row["program"])
            ElfVM.verify(puzzles[key], program)
            found[key] = program
    if set(found) != set(puzzles):
        raise ValueError("The anchor CSV does not cover the fixed hub test slice")
    if len(found["scored_0747"]) != 136:
        raise ValueError("Expected the 124,483 portfolio with the 136-instruction scored_0747 program")
    return found


def numeric_recipes(puzzle, program):
    """Read the provenance of each value after the independent replay check."""
    ElfVM.verify(puzzle, program)
    registers = list(puzzle.starts) + [None] * (puzzle.registers - len(puzzle.starts))
    seen = set(puzzle.starts)
    recipes = []
    for op, a, b, dest in program:
        left, right = registers[a], registers[b]
        if op == "+":
            value = left + right
        elif op == "-":
            value = left - right
        elif op == "*":
            value = left * right
        else:
            value = left // right
        if value not in seen:
            recipes.append((op, left, right, value))
            seen.add(value)
        registers[dest] = value
    return recipes


def hub_input(path, puzzles, fixture):
    with path.open("w", encoding="utf-8") as handle:
        for key in HUB_IDS:
            puzzle = puzzles[key]
            recipes = numeric_recipes(puzzle, fixture[key])
            print(key, puzzle.limit, puzzle.registers, len(puzzle.starts), len(puzzle.targets), 1,
                  *puzzle.starts, *sorted(puzzle.targets), file=handle)
            print(len(recipes), file=handle)
            for recipe in recipes:
                print(*recipe, file=handle)


def hub_result(path, puzzles, fixture):
    results = {}
    with path.open(encoding="utf-8") as handle:
        for header in handle:
            key, count = header.split()
            program = []
            for _ in range(int(count)):
                op, a, b, dest = next(handle).split()
                program.append([op, int(a), int(b), int(dest)])
            peak = ElfVM.verify(puzzles[key], program)
            old = fixture[key]
            old_values = {recipe[-1] for recipe in numeric_recipes(puzzles[key], old)}
            new_values = {recipe[-1] for recipe in numeric_recipes(puzzles[key], program)}
            if len(program) >= len(old) or len(new_values - old_values) < 12:
                raise ValueError(f"{key}: candidate missed the improvement or structural gate")
            if key not in results or len(program) < results[key]["ops"]:
                results[key] = {"id": key, "before": len(old), "ops": len(program),
                                "peak_live": peak, "new_values": len(new_values - old_values),
                                "removed_values": len(old_values - new_values), "program": program}
    return results


def run_hub_trial(executable, puzzles, fixture, destination, *, workers=2, trials=12, factoring=False):
    started = time.monotonic()
    with TemporaryDirectory(prefix="santa-hubs-") as directory:
        directory = Path(directory)
        inputs, outputs = directory / "puzzles.txt", directory / "results.txt"
        hub_input(inputs, puzzles, fixture)
        mode = "--factor-hubs" if factoring else "--joint-hubs"
        run = subprocess.run([str(executable), str(inputs), str(outputs), str(trials),
                              str(workers), "918137", "12", "-", mode],
                             text=True, capture_output=True, check=True, timeout=180)
        changed = hub_result(outputs, puzzles, fixture)
    match = re.search(r"Joint hubs: (\d+) searches, (\d+) bundles generated, (\d+) bundle selections",
                      run.stderr)
    if not match:
        raise ValueError("The native joint-hub metrics were absent")
    searches, bundles, selections = map(int, match.groups())
    baseline = sum(len(fixture[key]) for key in HUB_IDS)
    improvements = [changed[key] for key in HUB_IDS if key in changed]
    saved = sum(row["before"] - row["ops"] for row in improvements)
    report = [
        "## Shifted-factor structural benchmark" if factoring else "## Joint-hub structural benchmark",
        "",
        "| Puzzles | Reference instructions | Best replayed instructions | Instructions saved |",
        "|---:|---:|---:|---:|",
        f"| {len(HUB_IDS)} | {baseline:,} | {baseline-saved:,} | {saved} |",
        "",
        f"{searches} shared-hub searches generated {bundles:,} candidate bundles. "
        f"The reconstruction selected {selections} bundles across its trials.",
        f"Valid improving whole-program replacements: {len(improvements)}.",
    ]
    if improvements:
        report.extend(("", "| Puzzle | Reference | Candidate | New values | Removed values | Peak live |",
                       "|---|---:|---:|---:|---:|---:|"))
        for row in improvements:
            report.append(f"| {row['id']} | {row['before']} | {row['ops']} | {row['new_values']} | "
                          f"{row['removed_values']} | {row['peak_live']} |")
    if factoring:
        factors = re.search(r"Factored hubs: (\d+) shifted products, (\d+) fully factored, "
                            r"(\d+) shared factor candidates, (\d+) pair probes", run.stderr)
        if not factors:
            raise ValueError("The native shifted-factor metrics were absent")
        products, complete, anchors, probes = map(int, factors.groups())
        report.extend(("", f"The search examined {products:,} shifted products, fully factored "
                           f"{complete:,}, and retained {anchors:,} candidate shared factors. "
                           f"It also checked {probes:,} target sums and differences for new residuals."))
    report.extend(("", f"Elapsed time {time.monotonic()-started:.2f}s on {workers} workers."))
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    prefix = "factor_trial" if factoring else "hub_trial"
    (destination / f"{prefix}_improvements.json").write_text(
        json.dumps(improvements, separators=(",", ":")), encoding="utf-8")
    summary = "\n".join(report)
    (destination / f"{prefix}_report.md").write_text(summary + "\n", encoding="utf-8")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("puzzles", type=Path)
    parser.add_argument("reference", type=Path)
    parser.add_argument("workdir", type=Path)
    parser.add_argument("--compiler", default="g++")
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--factor-hubs", action="store_true")
    args = parser.parse_args()
    args.workdir.mkdir(parents=True, exist_ok=True)
    puzzles = read_puzzles(args.puzzles, HUB_IDS)
    fixture = read_hub_fixture(args.reference, puzzles)
    executable = (args.workdir / "hub_rebuild").resolve()
    compile_engine(Path(__file__).resolve().parent.parent / "regrow.cpp", executable, args.compiler)
    print(run_hub_trial(executable, puzzles, fixture, args.workdir, workers=args.workers,
                        factoring=args.factor_hubs))


if __name__ == "__main__":
    main()
