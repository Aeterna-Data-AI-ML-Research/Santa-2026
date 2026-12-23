# Step 1 · Foundation, baseline and benchmark

**Goal.** Build an independent engine (no public code or programs) and a benchmark that can tell whether later search ideas actually help. Focus puzzle: `scored_0345`, with starts [9, 11, 13, 21], 32 targets of 26–58 bits, value limit ≈ 2^58.9 and 48 registers. The reference is your submitted length, **186**, used only as the score to beat.

## What was built

| Module | Purpose |
|---|---|
| `core.py` | Puzzle loading and an exact referee (`replay`). Every program we report passes it. |
| `valueset.py` | A value-set state with an incremental index of every relation c = a op b inside the set. It provides a closure test (realisable or not), pruning and birth order. |
| `schedule.py` | Turns a value set into a register program. It uses priority-ordered derivation (each value takes its most recent operands) and list scheduling that reuses dying registers. |
| `construct.py` | Baseline constructor: recursive n = q·a ± r decomposition over a bounded pool of long-lived values. |
| `planted.py` | Synthetic instances: random 48-register programs from the same starts, with 32 targets matching the real puzzle's bit profile. The pruned witness length is a known upper bound. |
| `bench.py`, `solvers.py` | Parallel anytime benchmark. Dev seeds 100–105 are used for tuning; test seeds 200–205 are reported only. |
| `tests/test_core.py` | Referee rejections, index vs. brute-force rebuild under 300 random edits, end-to-end replays and planted witnesses. All 5 tests pass. |

## Key finding during the build

The first unconstrained constructor reached about **300** instructions on the real puzzle, but needed 53–68 live registers, so no valid program existed. Limiting operands to a pool of long-lived values plus per-target temporaries made it fit in 48 registers, at a cost of about 460 instructions. **Register pressure, not arithmetic, is the first wall** for a from-scratch engine.

## Results (60 s per run, 10 parallel workers)

| Suite | Runs | Mean gap to reference | Best gap | Mean length |
|---|---:|---:|---:|---:|
| Planted dev (UB 122–140) | 6 | +194% | +122% | 343 |
| Planted test | 6 | +158% | +106% | 298 |
| **Real `scored_0345` (ref 186)** | 4 | +145% | **+142% (450)** | 456 |

About 76 randomised constructions per minute, with 8–20% failing the register limit.

**Takeaway.** The baseline is valid but far from 186. The benchmark separates solvers clearly, which is what Steps 2–4 need. One caveat: planted targets share a hidden program, so they are more structured than the real puzzle's unrelated targets. Real-puzzle results stay the deciding metric.
