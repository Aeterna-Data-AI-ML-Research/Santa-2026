"""Run an isolated Santa 2026 Dev-20 benchmark and independently replay its programs."""
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
from dataclasses import dataclass
import json
import os
from pathlib import Path
import random
import subprocess
import time


DEV20_IDS = (
    "scored_0183", "scored_0218", "scored_0069", "scored_0744", "scored_0051",
    "scored_0729", "scored_0321", "scored_0774", "scored_0450", "scored_0255",
    "scored_0762", "scored_0581", "scored_0786", "scored_0155", "scored_0514",
    "scored_0628", "scored_0010", "scored_0990", "scored_0579", "scored_0688",
)


@dataclass(frozen=True)
class Puzzle:
    id: str
    starts: tuple
    targets: tuple
    limit: int
    registers: int


class ElfVM:
    """Independent reference using Python integers and register-by-register replay."""

    @staticmethod
    def verify(puzzle, program):
        cell = json.dumps(program, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
        if len(program) > 4096 or len(cell) > 131072:
            raise ValueError(f"{puzzle.id}: program exceeds the size limit")
        state = [None] * puzzle.registers
        state[:len(puzzle.starts)] = puzzle.starts
        seen = set(puzzle.starts)
        for i, instruction in enumerate(program):
            prefix = f"{puzzle.id}: step {i} {instruction!r}"
            if not isinstance(instruction, list) or len(instruction) != 4:
                raise ValueError(f"{prefix}: malformed instruction")
            op, li, ri, dest = instruction
            if any(type(r) is not int or not 0 <= r < puzzle.registers for r in (li,ri,dest)):
                raise ValueError(f"{prefix}: register out of bounds")
            left, right = state[li], state[ri]
            if left is None or right is None:
                raise ValueError(f"{prefix}: undefined read ({left}, {right})")
            if op == "+":
                value = left + right
            elif op == "*":
                value = left * right
            elif op == "-":
                if left <= right:
                    raise ValueError(f"{prefix}: nonpositive subtraction {left} - {right}")
                value = left - right
            elif op == "/":
                value, remainder = divmod(left, right)
                if remainder:
                    raise ValueError(f"{prefix}: inexact division {left} / {right}")
            else:
                raise ValueError(f"{prefix}: unsupported operator")
            if not 1 <= value <= puzzle.limit:
                raise ValueError(f"{prefix}: result {value} outside [1, {puzzle.limit}]")
            state[dest] = value
            seen.add(value)

        missing = set(puzzle.targets) - seen
        if missing:
            raise ValueError(f"{puzzle.id}: missing targets {sorted(missing)}")
        live = set()
        peak = 0
        for _, left, right, dest in reversed(program):
            peak = max(peak, len(live))
            live.discard(dest)
            live.update((left, right))
            peak = max(peak, len(live))
        return peak


def read_puzzles(path, keys=DEV20_IDS):
    wanted = set(keys)
    rows = {}
    with Path(path).open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            key = row["id"]
            if key not in wanted:
                continue
            rows[key] = Puzzle(key, tuple(json.loads(row["starting_values"])),
                               tuple(json.loads(row["targets"])), int(row["value_limit"]),
                               int(row["registers"]))
    if set(rows) != wanted:
        raise ValueError(f"Missing puzzle IDs: {sorted(wanted - rows.keys())}")
    return rows


def solve(executable, puzzle, *, seed=42, quick=False, options=()):
    # This process receives exactly one puzzle and the fixed experiment seed.
    header = (puzzle.limit, puzzle.registers, len(puzzle.starts), len(puzzle.targets), seed)
    data = " ".join(map(str, (*header, *puzzle.starts, *puzzle.targets))) + "\n"
    command = [str(executable), *(["--quick"] if quick else []), *options]
    started = time.monotonic()
    try:
        run = subprocess.run(command, input=data, capture_output=True, text=True,
                             check=True, timeout=30)
    except subprocess.CalledProcessError as error:
        raise RuntimeError(f"{puzzle.id}: constructor failed\n{error.stderr}") from error
    except subprocess.TimeoutExpired as error:
        raise RuntimeError(f"{puzzle.id}: exceeded the 30-second hard cap") from error
    lines = run.stdout.splitlines()
    count, basis, setup, residual, spills, completed, planned = map(int, lines[0].split())
    program = []
    for line in lines[1:]:
        op, left, right, dest = line.split()
        program.append([op, int(left), int(right), int(dest)])
    if (len(program) != count or basis > 38 or not 0 <= setup <= count
            or spills != 0 or not 1 <= completed <= planned):
        raise ValueError(f"{puzzle.id}: inconsistent native diagnostics {lines[0]!r}")
    peak = ElfVM.verify(puzzle, program)
    return {
        "id": puzzle.id, "ops": count, "targets": len(puzzle.targets),
        "basis_size": basis, "basis_ops": setup, "nonbasis_ops": count - setup,
        "max_shortest_target_plan_ops": residual, "peak_live": peak, "spills": spills,
        "scenarios_completed": completed, "scenarios_planned": planned,
        "seconds": round(time.monotonic() - started, 3), "program": program,
    }


def compile_engine(source, executable, compiler="g++"):
    subprocess.run([compiler, "-O3", "-std=c++17", "-Wall", "-Wextra", str(source),
                    "-o", str(executable)], check=True)


def expect_invalid(puzzle, program, expected):
    try:
        ElfVM.verify(puzzle, program)
    except ValueError as caught:
        if expected in str(caught):
            return
        raise AssertionError(f"Unexpected VM failure: {caught}") from caught
    raise AssertionError(f"VM accepted negative control: {expected}")


def audit(executable, puzzles, source):
    lines = Path(source).read_text(encoding="utf-8").splitlines()
    for label, start_text, count in (
        ("Shared basis scoring", "const Step* chosen = nullptr;", 24),
        ("Exact quotient and remainder", "const int stride =", 32),
        ("48-register scheduler", "auto priority =", 24),
    ):
        start = next(i for i, line in enumerate(lines) if start_text in line)
        print(f"\n{label}")
        print("\n".join(lines[start:start+count]))

    toy = Puzzle("official_toy", (3,), (1,2,5,8), 9, 48)
    program = [["/",0,0,1], ["-",0,1,2], ["+",0,2,3], ["+",0,3,4]]
    ElfVM.verify(toy, program)
    expect_invalid(toy, [["-",0,0,1]], "nonpositive subtraction")
    expect_invalid(toy, [["/",0,0,1], ["+",1,1,2], ["/",0,2,3]], "inexact division")
    expect_invalid(toy, [["*",0,0,1], ["+",0,1,2]], "outside")
    expect_invalid(toy, [["+",0,47,1]], "undefined read")
    expect_invalid(toy, program[:-1], "missing targets")

    # Neither this gate nor the native process receives a baseline or CSV path.
    puzzle = puzzles["scored_0688"]
    permutation = list(puzzle.targets)
    random.Random(0).shuffle(permutation)
    other = Puzzle(puzzle.id, puzzle.starts, tuple(permutation), puzzle.limit, puzzle.registers)
    started = time.monotonic()
    first = solve(executable, puzzle, quick=True)
    second = solve(executable, other, quick=True)
    if first["program"] != second["program"]:
        raise AssertionError("Target permutation changed the deterministic constructor output")
    print(f"Isolation, exact replay controls and target-order audit passed. "
          f"Permutation runs took {time.monotonic() - started:.3f}s.")


def run_dev20(executable, puzzles, destination, workers=None):
    started = time.monotonic()
    cores = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count()
    max_workers = workers or min(8, cores or 1)
    print(f"Dev-20 worker count: {max_workers}.", flush=True)
    pool = ThreadPoolExecutor(max_workers=max_workers)
    try:
        tasks = {pool.submit(solve, executable, puzzles[key]): key for key in DEV20_IDS}
        results = {}
        for task in as_completed(tasks):
            key = tasks[task]
            results[key] = task.result()
    finally:
        pool.shutdown(wait=True, cancel_futures=True)
    ordered = [results[key] for key in DEV20_IDS]
    with Path(destination).open("w", encoding="utf-8") as handle:
        json.dump(ordered, handle, separators=(",", ":"))
    print(f"Saved and verified all {len(ordered)} standalone programs in {time.monotonic()-started:.2f}s.")
    return ordered


def measured_baseline(path, puzzles):
    # This is called only after the standalone programs are saved.
    selected = {}
    with Path(path).open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            key = row["id"]
            if key in puzzles:
                program = json.loads(row["program"])
                selected[key] = {"ops": len(program), "peak_live": ElfVM.verify(puzzles[key],program)}
    if set(selected) != set(puzzles):
        raise ValueError("The baseline does not cover Dev-20 exactly")
    return selected


def comparison(results, baseline, destination=None):
    targets = sum(row["targets"] for row in results)
    n = len(results)
    reference = sum(baseline[row["id"]]["ops"] for row in results)
    raw = sum(row["ops"] for row in results)
    hybrid = sum(min(row["ops"],baseline[row["id"]]["ops"]) for row in results)
    wins = [{**{key: row[key] for key in ("id","ops","peak_live")},
             "baseline_ops": baseline[row["id"]]["ops"],
             "saving": baseline[row["id"]]["ops"] - row["ops"]}
            for row in results if row["ops"] < baseline[row["id"]]["ops"]]
    lines = [
        "| Dev-20 | Instructions | Ops/puzzle | Ops/target | Peak live = 48 | Spills | Delta vs baseline |",
        "|---|---:|---:|---:|---:|---:|---:|",
        f"| Standalone compact basis | {raw:,} | {raw/n:.2f} | {raw/targets:.3f} | "
        f"{sum(row['peak_live']==48 for row in results)} | {sum(row['spills'] for row in results)} | {raw-reference:+,} |",
        f"| Verified reference | {reference:,} | {reference/n:.2f} | {reference/targets:.3f} | "
        f"{sum(row['peak_live']==48 for row in baseline.values())} | — | 0 |",
        f"| Hypothetical per-puzzle minimum | {hybrid:,} | {hybrid/n:.2f} | {hybrid/targets:.3f} | "
        f"— | — | {hybrid-reference:+,} |",
    ]
    lines.extend(("", f"Outright wins: {len(wins)} of {n}. "
                  f"Per-puzzle minimum savings: {reference-hybrid}; experiment threshold: 40."))
    limited = [f"{row['id']} ({row['scenarios_completed']}/{row['scenarios_planned']})"
               for row in results if row["scenarios_completed"] < row["scenarios_planned"]]
    lines.append("Puzzles that reached the search cutoff: " + (", ".join(limited) if limited else "0") + ".")
    for win in wins:
        lines.append(f"- {win['id']}: {win['baseline_ops']} → {win['ops']} "
                     f"(saved {win['saving']}; peak_live {win['peak_live']}).")
    heads = sorted(results, key=lambda row: row["ops"]-baseline[row["id"]]["ops"], reverse=True)
    lines.extend(("", f"Standalone basis setup: {sum(row['basis_ops'] for row in results):,} ops. "
                  f"Target construction: {sum(row['nonbasis_ops'] for row in results):,} ops.",
                  "Largest standalone gaps."))
    for row in heads[:3]:
        lines.append(f"- {row['id']}: {row['ops']} vs. {baseline[row['id']]['ops']} ops; "
                     f"{row['basis_ops']} basis and {row['nonbasis_ops']} target construction; "
                     f"{row['basis_size']} basis values; longest shortest isolated target plan "
                     f"{row['max_shortest_target_plan_ops']} ops; peak {row['peak_live']}.")
    report = "\n".join(lines)
    if destination:
        Path(destination).write_text(report + "\n", encoding="utf-8")
    return report


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("puzzles", type=Path)
    parser.add_argument("workdir", type=Path)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--compiler", default=os.environ.get("CXX", "g++"))
    parser.add_argument("--workers", type=int)
    args = parser.parse_args()
    args.workdir.mkdir(parents=True, exist_ok=True)
    source = Path(__file__).with_name("compact_basis.cpp")
    executable = (args.workdir / "compact_basis").resolve()
    puzzles = read_puzzles(args.puzzles)
    compile_engine(source, executable, args.compiler)
    audit(executable, puzzles, source)
    result_path = args.workdir / "dev20_programs.json"
    results = run_dev20(executable, puzzles, result_path, workers=args.workers)
    baseline = measured_baseline(args.baseline, puzzles)
    print(comparison(results, baseline, args.workdir / "dev20_report.md"))


if __name__ == "__main__":
    main()
