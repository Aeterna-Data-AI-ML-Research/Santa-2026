# Dev‑20 register-native free-divisor constructor

| Run | Verified | Instructions | Mean per puzzle | Target bits per instruction | Δ vs. reference |
|---|---:|---:|---:|---:|---:|
| Standalone free-divisor constructor | 20/20 | 7,282 | 364.10 | 4.513 | +2,733 |
| Dev‑20 reference | 20/20 | 4,549 | 227.45 | 7.224 | 0 |

Matched v10 comparison across 18 puzzles. The new constructor used 6,408 instructions against 7,461, a difference of -1,053.

| Puzzle | Reference | Standalone | Δ | Target bits per instruction | Peak live |
|---|---:|---:|---:|---:|---:|
| `scored_0183` | 265 | 432 | +167 | 4.352 | 44 |
| `scored_0218` | 262 | 473 | +211 | 3.977 | 46 |
| `scored_0069` | 262 | 412 | +150 | 4.564 | 46 |
| `scored_0744` | 261 | 406 | +145 | 4.625 | 45 |
| `scored_0051` | 260 | 434 | +174 | 4.345 | 43 |
| `scored_0729` | 259 | 431 | +172 | 4.354 | 46 |
| `scored_0321` | 259 | 441 | +182 | 4.252 | 45 |
| `scored_0774` | 258 | 401 | +143 | 4.680 | 44 |
| `scored_0450` | 257 | 408 | +151 | 4.593 | 40 |
| `scored_0255` | 256 | 401 | +145 | 4.710 | 45 |
| `scored_0762` | 249 | 389 | +140 | 4.677 | 46 |
| `scored_0581` | 237 | 381 | +144 | 4.476 | 46 |
| `scored_0786` | 226 | 360 | +134 | 4.562 | 44 |
| `scored_0155` | 210 | 353 | +143 | 4.264 | 42 |
| `scored_0514` | 201 | 328 | +127 | 4.302 | 41 |
| `scored_0628` | 196 | 312 | +116 | 4.379 | 43 |
| `scored_0010` | 167 | 235 | +68 | 5.120 | 38 |
| `scored_0990` | 161 | 242 | +81 | 4.965 | 41 |
| `scored_0579` | 156 | 228 | +72 | 4.931 | 40 |
| `scored_0688` | 147 | 215 | +68 | 5.056 | 40 |

Outright wins against the portfolio reference. **0 of 20**.

The strict **below 5,000** gate was missed at **7,282 instructions**. The programs cover 32,861.7 target bits.

| Retained instruction category | Instructions |
|---|---:|
| Seed core | 239 |
| Direct arithmetic (no quotient recursion) | 0 |
| Quotient depth 1 | 3,642 |
| Quotient depth 2 | 3,236 |
| Quotient depth 3 | 165 |
| Quotient depth 4 | 0 |
| Quotient depth 5 | 0 |
| Quotient depth 6 | 0 |
| Quotient depth 7 or more | 0 |

Mixed-divisor completion routes accounted for 7,018 retained instructions. They share the quotient-depth rows above.
Register allocation recorded 6,385 overwrites of occupied slots before dead-code elimination. 6,385 of those events occurred at instructions retained in the final trace. Retained recomputations of previously evicted values cost 88 instructions, already included in the total.
Dead-code elimination removed 0 instructions. Register compaction preserved the remaining operation order.

The one-second permutation gate used the bounded audit profile and replayed two identical 248-instruction programs in 0.582s. The fixed Dev‑20 sweep took 12.19s wall time. The slowest puzzle took 2.86s.

A separate full-search check on `scored_0688` produced the same 215-instruction trace in both target orders. The permuted full run took 1.209s. The earlier unbounded implementation hit the 30-second cap on `scored_0183` and aborted before producing a benchmark. The measured run above used bounded recursive branching and deferred two-step catalog generation.

The independent replay covered the 20 standalone traces before the runner read the reference and v10 records. [Verified programs](dev20_programs.json) · [Audit and exact source excerpts](audit.txt) · [Full-search permutation check](full_permutation_check.json)
