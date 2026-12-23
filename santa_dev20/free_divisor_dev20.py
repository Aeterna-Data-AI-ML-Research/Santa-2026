"""Audit and score the standalone register-native constructor on the fixed Dev‑20."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import replace
import json
from math import log2
from pathlib import Path
import subprocess
import threading
import time

from benchmark import DEV20_IDS, ElfVM, Puzzle, compile_engine, expect_invalid, measured_baseline, read_puzzles


class NativeRuns:
    def __init__(self, executable):
        self.executable = executable
        self.active = set()
        self.lock = threading.Lock()
        self.failed = False

    def cancel(self):
        with self.lock:
            self.failed = True
            for process in self.active:
                if process.poll() is None:
                    process.kill()

    def solve(self, puzzle, *, gate=False, timeout=30):
        header = (puzzle.limit, puzzle.registers, len(puzzle.starts), len(puzzle.targets), 42)
        data = " ".join(map(str, (*header,*puzzle.starts,*puzzle.targets)))+"\n"
        command = [str(self.executable),*(["--gate"] if gate else [])]
        started = time.monotonic()
        with self.lock:
            if self.failed:
                raise RuntimeError(f"{puzzle.id}: another case failed")
            process = subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE,text=True)
            self.active.add(process)
        try:
            try:
                stdout, stderr = process.communicate(data,timeout=timeout)
            except subprocess.TimeoutExpired as error:
                process.kill()
                process.communicate()
                raise RuntimeError(f"{puzzle.id}: native process exceeded {timeout:.2f}s") from error
            if process.returncode:
                raise RuntimeError(f"{puzzle.id}: native process exited {process.returncode}\n{stderr}")
            info, *rows = stdout.splitlines()
            count,raw,seed,evictions,raw_evictions,reloads,completion,*depth = map(int,info.split())
            program = []
            for line in rows:
                op,a,b,dest = line.split()
                program.append([op,int(a),int(b),int(dest)])
            peak = ElfVM.verify(puzzle,program)
            if count!=len(program) or count>raw or raw>4096 or seed+sum(depth)!=count or len(depth)!=8:
                raise ValueError(f"{puzzle.id}: artifact and native accounting differ")
            return {
                "id":puzzle.id,"program":program,"ops":count,"raw_ops":raw,"seed_ops":seed,
                "evictions_at_retained_steps":evictions,"raw_evictions":raw_evictions,
                "reload_ops":reloads,"completion_ops":completion,"quotient_depth_ops":depth,
                "peak_live":peak,"target_bits":sum(map(log2,puzzle.targets)),
                "seconds":time.monotonic()-started,
            }
        finally:
            with self.lock:
                self.active.discard(process)


def audit(engine, puzzles, source, gate_only=False):
    import numpy as np

    started = time.monotonic()
    lines = source.read_text(encoding="utf-8").splitlines()
    for label, marker, count in (
        ("Free-divisor congruence", "// AUDIT free-divisor congruence", 26),
        ("Register eviction", "// AUDIT eviction policy", 24),
        ("Physical instruction emitter", "// AUDIT physical instruction emitter", 28),
    ):
        first = next(i for i,line in enumerate(lines) if marker in line)+1
        print(f"\n{label} ({source.name} {first+1}–{first+count})")
        print("\n".join(f"{i+1:4d} {lines[i]}" for i in range(first,first+count)),flush=True)

    toy = Puzzle("official_toy",(3,),(1,2,5,8),9,48)
    legal = [["/",0,0,1],["-",0,1,2],["+",0,2,3],["+",0,3,4]]
    ElfVM.verify(toy,legal)
    expect_invalid(toy,[["-",0,0,1]],"nonpositive subtraction")
    expect_invalid(toy,[["/",0,0,1],["+",1,1,2],["/",0,2,3]],"inexact division")
    expect_invalid(toy,[["*",0,0,1],["+",0,1,2]],"outside")
    expect_invalid(toy,[["+",0,47,1]],"undefined read")
    expect_invalid(toy,legal[:-1],"missing targets")

    puzzle = puzzles["scored_0688"]
    permuted = replace(puzzle,targets=tuple(map(int,np.random.default_rng(0).permutation(puzzle.targets))))
    if puzzle.targets==permuted.targets:
        raise AssertionError("target permutation did not change the input")
    gate_started = time.monotonic()
    with ThreadPoolExecutor(max_workers=2) as pool:
        a = pool.submit(engine.solve,puzzle,gate=gate_only,timeout=1)
        b = pool.submit(engine.solve,permuted,gate=gate_only,timeout=1)
        first,second = a.result(),b.result()
    elapsed = time.monotonic()-gate_started
    if elapsed>1:
        raise TimeoutError(f"target-order gate took {elapsed:.3f}s, limit 1.000s")
    if first["program"]!=second["program"]:
        raise AssertionError("target-order permutation changed the emitted program")
    if time.monotonic()-started>=60:
        raise TimeoutError("dry-run audit exceeded 60 seconds")
    print(f"Exact VM controls passed (1 positive, 5 negative). The target-order gate "
          f"replayed two identical {first['ops']}-instruction programs in {elapsed:.3f}s.",flush=True)
    return {"seconds":elapsed,"ops":first["ops"],"gate_profile":gate_only,"identical_program":True}


def run(engine,puzzles,workers):
    before = time.monotonic()
    pool = ThreadPoolExecutor(max_workers=workers)
    futures = {pool.submit(engine.solve,puzzles[key]):key for key in DEV20_IDS}
    output = {}
    try:
        for future in as_completed(futures,timeout=900):
            r = future.result()
            output[r["id"]] = r
            print(f"{r['id']} {r['ops']} ops, peak {r['peak_live']}, {r['seconds']:.2f}s",flush=True)
    except BaseException:
        engine.cancel()
        raise
    finally:
        pool.shutdown(wait=True,cancel_futures=True)
    if set(output)!=set(DEV20_IDS):
        raise ValueError("incomplete standalone experiment")
    return [output[key] for key in DEV20_IDS],time.monotonic()-before


def report(results, reference, v10, audit_info, elapsed):
    count = len(results)
    total = sum(r["ops"] for r in results)
    ref = sum(reference[r["id"]]["ops"] for r in results)
    total_bits = sum(r["target_bits"] for r in results)
    pairs = [r for r in results if r["id"] in v10]
    matched = sum(r["ops"] for r in pairs)
    historical = sum(v10[r["id"]] for r in pairs)
    outright = [r["id"] for r in results if r["ops"]<reference[r["id"]]["ops"]]
    profile = "bounded audit profile" if audit_info["gate_profile"] else "benchmark configuration"
    lines = [
        "# Dev‑20 register-native free-divisor constructor",
        "",
        "| Run | Verified | Instructions | Mean per puzzle | Target bits per instruction | Δ vs. reference |",
        "|---|---:|---:|---:|---:|---:|",
        f"| Standalone free-divisor constructor | {count}/20 | {total:,} | {total/count:.2f} | {total_bits/total:.3f} | {total-ref:+,} |",
        f"| Dev‑20 reference | 20/20 | {ref:,} | {ref/20:.2f} | {total_bits/ref:.3f} | 0 |",
        "",
        f"Matched v10 comparison across {len(pairs)} puzzles. The new constructor used "
        f"{matched:,} instructions against {historical:,}, a difference of {matched-historical:+,}.",
        "",
        "| Puzzle | Reference | Standalone | Δ | Target bits per instruction | Peak live |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for r in results:
        baseline = reference[r["id"]]["ops"]
        lines.append(f"| `{r['id']}` | {baseline} | {r['ops']} | {r['ops']-baseline:+} | "
                     f"{r['target_bits']/max(1,r['ops']):.3f} | {r['peak_live']} |")
    lines.extend([
        "",
        f"Outright wins against the portfolio reference. **{len(outright)} of 20**"
        + (f" ({', '.join(outright)})." if outright else "."),
        "",
        f"The strict **below 5,000** gate {'passed' if total<5000 else 'was missed'} "
        f"at **{total:,} instructions**. The programs cover {total_bits:,.1f} target bits.",
        "",
        "| Retained instruction category | Instructions |",
        "|---|---:|",
        f"| Seed core | {sum(r['seed_ops'] for r in results):,} |",
    ])
    for depth in range(8):
        n = sum(r["quotient_depth_ops"][depth] for r in results)
        label = "Direct arithmetic (no quotient recursion)" if depth==0 else f"Quotient depth {depth}" + (" or more" if depth==7 else "")
        lines.append(f"| {label} | {n:,} |")
    lines.extend([
        "",
        f"Mixed-divisor completion routes accounted for {sum(r['completion_ops'] for r in results):,} retained instructions. They share the quotient-depth rows above.",
        f"Register allocation recorded {sum(r['raw_evictions'] for r in results):,} overwrites of occupied slots before dead-code elimination. "
        f"{sum(r['evictions_at_retained_steps'] for r in results):,} of those events occurred at instructions retained in the final trace. "
        f"Retained recomputations of previously evicted values cost {sum(r['reload_ops'] for r in results):,} instructions, already included in the total.",
        f"Dead-code elimination removed {sum(r['raw_ops']-r['ops'] for r in results):,} instructions. "
        f"Register compaction preserved the remaining operation order.",
        "",
        f"The one-second permutation gate used the {profile} and replayed two identical "
        f"{audit_info['ops']}-instruction programs in {audit_info['seconds']:.3f}s. "
        f"The fixed Dev‑20 sweep took {elapsed:.2f}s wall time. "
        f"The slowest puzzle took {max(r['seconds'] for r in results):.2f}s.",
    ])
    return "\n".join(lines)+"\n"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("puzzles",type=Path)
    cli.add_argument("reference",type=Path)
    cli.add_argument("v10",type=Path)
    cli.add_argument("output",type=Path)
    cli.add_argument("--workers",type=int,default=6)
    cli.add_argument("--gate-profile",action="store_true",
                     help="run the one-second audit with its bounded search profile")
    cli.add_argument("--audit-only",action="store_true")
    args = cli.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    puzzles = read_puzzles(args.puzzles,DEV20_IDS)
    source = Path(__file__).with_name("free_divisor.cpp")
    executable = args.output.resolve()/"free_divisor"
    compile_engine(source,executable)
    engine = NativeRuns(executable)
    audit_info = audit(engine,puzzles,source,args.gate_profile)
    if args.audit_only:
        return
    results,elapsed = run(engine,puzzles,args.workers)
    (args.output/"dev20_programs.json").write_text(json.dumps(results,separators=(",",":"))+"\n",encoding="utf-8")
    # Both prior runs are first read after the independent standalone programs are saved.
    reference = measured_baseline(args.reference,puzzles)
    if sum(value["ops"] for value in reference.values())!=4549:
        raise ValueError("the fixed Dev‑20 reference must contain 4,549 instructions")
    historical = json.loads(args.v10.read_text(encoding="utf-8"))
    v10 = {r["id"]:r["ops"] for r in historical["results"] if "ops" in r}
    if set(v10)-set(DEV20_IDS) or sum(v10.values())!=7461 or len(v10)!=18:
        raise ValueError("expected the verified v10 result on 18 Dev‑20 cases")
    md = report(results,reference,v10,audit_info,elapsed)
    (args.output/"report.md").write_text(md,encoding="utf-8")
    print("\n"+md,flush=True)


if __name__=="__main__":
    main()
