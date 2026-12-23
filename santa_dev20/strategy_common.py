"""Run a frozen strategy configuration and replay every standalone program."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

from benchmark import compile_engine, read_puzzles, solve


def strategy_case(engine, puzzle, config, model_path=None):
    args = ["--profile", *(str(x) for x in config["profile"])]
    if config.get("learned"):
        strength, width = config["learned"]
        args.extend(("--learned", str(model_path), str(strength), str(width)))
    return solve(engine, puzzle, quick=True, seed=config.get("seed", 42), options=args)


def evaluate_strategy(data_path, engine, configurations, model_path=None, workers=6):
    puzzles = read_puzzles(data_path, configurations)

    def run(key):
        try:
            return strategy_case(engine, puzzles[key], configurations[key], model_path)
        except (RuntimeError, ValueError) as error:
            return {"id": key, "error": str(error)}

    with ThreadPoolExecutor(max_workers=workers) as executor:
        return list(executor.map(run, configurations))


def strategy_summary(results, reference):
    verified = [row for row in results if "ops" in row]
    comparable = [row for row in verified if row["id"] in reference]
    ops = sum(row["ops"] for row in comparable)
    baseline = sum(reference[row["id"]]["ops"] for row in comparable)
    improvements = {row["id"]: reference[row["id"]]["ops"] - row["ops"] for row in comparable
                    if row["ops"] < reference[row["id"]]["ops"]}
    return {
        "puzzles": len(results), "verified": len(verified), "on_reference": len(comparable),
        "ops": ops, "reference_ops": baseline, "wins": improvements,
        "peak_48": sum(row["peak_live"] == 48 for row in comparable),
    }
