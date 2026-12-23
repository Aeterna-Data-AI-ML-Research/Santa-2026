"""Unattended improvement run starting from an existing submission.

Each job runs our own local search (walk / repair / reroute, register-feasible
at every step) from one puzzle's submitted program. Equal-length moves are
allowed, so the search walks across alternative programs; only strictly
shorter, replay-verified programs are saved. The input submission is never
modified: the merge writes a separate candidate file.

  python -m elfsearch.improve --submission ../submission_124472.csv --out runs/overnight \\
      --hours 3 --workers 5 --per-puzzle 900
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import random
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from .core import load_puzzles, replay
from .schedule import recipes_of
from .solvers import Result

ROOT = Path(__file__).resolve().parents[1]
csv.field_size_limit(10**9)


def read_submission(path) -> dict:
    with open(path, newline="", encoding="utf-8-sig") as h:
        return {r["id"]: json.loads(r["program"]) for r in csv.DictReader(h)}


def atomic_write(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + f".{os.getpid()}.tmp")
    tmp.write_text(text)
    tmp.replace(path)


def rank_puzzles(puzzles, sub, min_len: int = 100) -> list[str]:
    """Longest relative to a least-squares size model first (most likely slack)."""
    import numpy as np
    ids, X, y = [], [], []
    for k, p in puzzles.items():
        if len(sub[k]) < min_len:
            continue
        bits = sum(math.log2(t) for t in p.targets)
        X.append([1, len(p.targets), bits, len(p.starts), math.log2(max(p.starts) + 1)])
        y.append(len(sub[k]))
        ids.append(k)
    X, y = np.array(X), np.array(y, dtype=float)
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ coef
    return [ids[i] for i in np.argsort(-resid)]


def run_job(job: dict) -> dict:
    from .search import LocalSearch
    k, end = job["id"], job["end"]
    puzzles = load_puzzles(job["puzzles"])
    p = puzzles[k]
    base = read_submission(job["submission"])[k]
    order = list(dict.fromkeys(replay(p, base)))
    rng = random.Random(job["seed"])
    res = Result(best=len(base))
    t0 = time.time()
    until = min(end, t0 + job["seconds"])
    out = {"id": k, "start": len(base), "best": len(base), "seed": job["seed"], "began": round(t0)}
    try:
        ls = LocalSearch(p, order, rng, track_pairs=True)
        ls.prefer = recipes_of(p, base)
        ls.run(res, t0, until, mix=job["mix"], temp=job["temp"], cap=len(base) + job["excess"])
        out["stats"] = ls.stats
        if res.program is not None and len(res.program) < len(base):
            replay(p, res.program)
            out["best"] = len(res.program)
            out["program"] = res.program
            found = Path(job["out"]) / "found"
            found.mkdir(exist_ok=True)
            atomic_write(found / f"{k}.json", json.dumps(res.program))
    except Exception as e:  # one puzzle must never stop the run
        out["error"] = f"{type(e).__name__}: {e}"[:300]
    out["wall"] = round(time.time() - t0, 1)
    return out


def merge(puzzles, sub, out: Path) -> dict:
    merged = dict(sub)
    gains = {}
    for f in sorted((out / "found").glob("*.json")) if (out / "found").exists() else []:
        k = f.stem
        prog = json.loads(f.read_text())
        replay(puzzles[k], prog)
        if len(prog) < len(merged[k]):
            gains[k] = (len(sub[k]), len(prog))
            merged[k] = prog
    total = 0
    for k, p in puzzles.items():  # full independent re-verification
        replay(p, merged[k])
        total += len(merged[k])
    path = out / "submission_candidate.csv"
    with open(path, "w", newline="") as h:
        w = csv.writer(h, lineterminator="\n")
        w.writerow(("id", "program"))
        for k in sub:
            w.writerow((k, json.dumps(merged[k], separators=(",", ":"))))
    return {"score": total, "gains": gains, "path": str(path)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--submission", type=Path, required=True)
    ap.add_argument("--puzzles", type=Path, default=ROOT / "puzzles.csv")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--hours", type=float, default=3.0)
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--per-puzzle", type=float, default=900)
    ap.add_argument("--temp", type=float, default=0.35)
    ap.add_argument("--excess", type=int, default=3, help="max length above the incumbent while walking")
    ap.add_argument("--mix", default="0.4,0.2,0.4", help="walk,repair,reroute probabilities")
    ap.add_argument("--ids", default="", help="comma-separated ids (default: ranked list)")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    puzzles = load_puzzles(a.puzzles)
    sub = read_submission(a.submission)
    start_score = sum(len(v) for v in sub.values())
    ids = a.ids.split(",") if a.ids else rank_puzzles(puzzles, sub)
    t_start = time.time()
    end = t_start + a.hours * 3600
    mix = tuple(float(x) for x in a.mix.split(","))
    done = set()
    log = a.out / "results.jsonl"
    if log.exists():  # resume: skip puzzles already finished
        done = {json.loads(l)["id"] for l in log.read_text().splitlines() if l.strip()}
    queue = [k for k in ids if k not in done]
    status = {"started": round(t_start), "end": round(end), "start_score": start_score, "workers": a.workers,
              "per_puzzle": a.per_puzzle, "queued": len(queue), "finished": 0, "improved": {}, "errors": 0,
              "sched_fail": 0, "moves_accepted": 0}

    def write_status():
        status["elapsed_min"] = round((time.time() - t_start) / 60, 1)
        atomic_write(a.out / "status.json", json.dumps(status, indent=1))

    write_status()
    with ProcessPoolExecutor(a.workers) as ex:
        running = {}
        it = iter(queue)

        def submit_next():
            for k in it:
                if time.time() > end - 60:
                    return
                job = {"id": k, "end": end, "seconds": a.per_puzzle, "seed": random.randrange(10**9),
                       "puzzles": str(a.puzzles), "submission": str(a.submission), "out": str(a.out),
                       "mix": mix, "temp": a.temp, "excess": a.excess}
                running[ex.submit(run_job, job)] = k
                return

        for _ in range(a.workers):
            submit_next()
        while running:
            fut = next(as_completed(running))
            running.pop(fut)
            r = fut.result()
            with open(log, "a") as h:
                h.write(json.dumps({x: y for x, y in r.items() if x != "program"}) + "\n")
            status["finished"] += 1
            status["errors"] += "error" in r
            st = r.get("stats", {})
            status["sched_fail"] += st.get("sched_fail", 0)
            status["moves_accepted"] += sum(v[1] for kk, v in st.items() if isinstance(v, list))
            status.setdefault("drift", []).append(st.get("len_max", r["start"]) - r["start"])
            if r["best"] < r["start"]:
                status["improved"][r["id"]] = [r["start"], r["best"]]
            write_status()
            submit_next()
    result = merge(puzzles, sub, a.out)
    status.update({"final_score": result["score"], "candidate": result["path"], "done": True})
    write_status()
    print(json.dumps(status, indent=1))


if __name__ == "__main__":
    main()
