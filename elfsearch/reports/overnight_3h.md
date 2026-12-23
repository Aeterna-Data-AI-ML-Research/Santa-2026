# 3-hour unattended improvement run · 14 Dec 2026, 08:42–11:45

**Goal.** Lower the 124,472 submission by searching around each submitted program with our own engine (walk, repair and reroute moves), keeping every state within 48 registers.

**Result.** 60 puzzles × 15 minutes (885 worker-minutes): **0 improvements, 0 errors.** The merged candidate re-verified all 1,000 programs at 124,472 and is byte-identical to `submission_124472.csv` (SHA-256 `7e4b8197…d984`).

## Setup

* `python -m elfsearch.improve`, with 5 workers (6 Codex workers shared the machine), 15 minutes per puzzle and a hard stop at 3 hours. It resumes from `results.jsonl` and writes improvements to `found/` as they appear.
* Puzzles were ranked by residual length against a least-squares size model, at least 100 instructions each.
* The scheduler prefers the last valid program's recipes, so submitted programs schedule exactly.

## Changes during the run

| Time | Observation | Change |
|---|---|---|
| 09:13 | The search drifted +6.5 (median) to +23 above the incumbent; 43% of accepted moves were undone for registers | Added a cap of incumbent + 3, lowered the temperature from 0.25 to 0.15 and restarted |
| 09:45 | Drift +1/+2, register reverts ≈ 80 per puzzle, but some puzzles had about 17k cap rejections | Monitored |
| 10:17 | **Bug:** the walk could add and prune the same value, and rollback re-added it, so unused values accumulated (cost 174→188 while the program stayed 174) | Rollback now restores a snapshot, and V is trimmed to the scheduled program after each success. Restarted |
| 10:47 | Zero cap rejections, 45k–95k move attempts per puzzle | No change |

The rollback bug also affected the walk move in the Step 2/3 benchmarks, so their reported lengths were somewhat inflated.

## Interpretation

Each 15-minute run visited thousands of equal-length alternative programs and never found a shorter one. These rows are the ones the public community has searched with far more compute. At this budget and engine maturity, the search did not find a shorter program.
