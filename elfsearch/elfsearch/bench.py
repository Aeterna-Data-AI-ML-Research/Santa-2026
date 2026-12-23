"""Benchmark runner.

Suites:
  dev   planted instances, seeds 100..105 (used to tune)
  test  planted instances, seeds 200..205 (reported, never tuned on)
  real  the competition puzzle (scored_0345 by default); reference = 186

Example:
  python -m elfsearch.bench --solvers greedy --suites dev,test,real --budget 60 --seeds 2 --out runs/step1.json
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from .core import load_puzzle
from .planted import make_planted

ROOT = Path(__file__).resolve().parents[1]
SUITES = {"dev": range(100, 106), "test": range(200, 206)}
REAL_REF = {"scored_0345": 186}


def instance(name: str, real_id: str):
    base = load_puzzle(ROOT / "puzzles.csv", real_id)
    if name == "real":
        return base, REAL_REF.get(real_id)
    inst = make_planted(base, int(name.split(":")[1]))
    return inst.puzzle, inst.ub


def run_job(job: dict) -> dict:
    from .solvers import SOLVERS  # imported in the worker process
    p, ref = instance(job["instance"], job["real_id"])
    t0 = time.time()
    res = SOLVERS[job["solver"]](p, job["budget"], job["seed"], **job.get("cfg", {}))
    return {**job, "ref": ref, "best": res.best, "trace": res.trace, "stats": res.stats,
            "program": res.program, "wall": round(time.time() - t0, 1)}


def summarise(rows: list[dict]) -> str:
    out = ["| solver | suite | runs | feasible | mean gap to reference | best gap | mean length |",
           "|---|---|---:|---:|---:|---:|---:|"]
    keys = sorted({(r["solver"], r["suite"]) for r in rows})
    for solver, suite in keys:
        rs = [r for r in rows if r["solver"] == solver and r["suite"] == suite]
        ok = [r for r in rs if r["best"] is not None]
        gaps = [(r["best"] - r["ref"]) / r["ref"] for r in ok]
        out.append(f"| {solver} | {suite} | {len(rs)} | {len(ok)} | "
                   f"{statistics.mean(gaps):+.1%} | {min(gaps):+.1%} | "
                   f"{statistics.mean(r['best'] for r in ok):.1f} |" if ok else
                   f"| {solver} | {suite} | {len(rs)} | 0 | – | – | – |")
    return "\n".join(out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--solvers", default="greedy")
    ap.add_argument("--suites", default="dev,test,real")
    ap.add_argument("--real-id", default="scored_0345")
    ap.add_argument("--budget", type=float, default=60)
    ap.add_argument("--seeds", type=int, default=2)
    ap.add_argument("--real-seeds", type=int, default=0, help="seeds on the real puzzle (default: --seeds)")
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--cfg", default="{}", help="JSON config passed to every solver")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    jobs = []
    for suite in a.suites.split(","):
        names = ["real"] if suite == "real" else [f"{suite}:{s}" for s in SUITES[suite]]
        nseeds = (a.real_seeds or a.seeds) if suite == "real" else a.seeds
        for name in names:
            for solver in a.solvers.split(","):
                for seed in range(nseeds):
                    jobs.append({"instance": name, "suite": suite, "solver": solver, "seed": seed,
                                 "budget": a.budget, "real_id": a.real_id, "cfg": json.loads(a.cfg)})
    t0 = time.time()
    with ProcessPoolExecutor(a.jobs) as ex:
        rows = list(ex.map(run_job, jobs))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(rows))
    print(summarise(rows))
    print(f"{len(jobs)} jobs in {time.time() - t0:.0f}s -> {a.out}")


if __name__ == "__main__":
    main()
