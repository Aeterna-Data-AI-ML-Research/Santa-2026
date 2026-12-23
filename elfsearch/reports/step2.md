# Step 2 · Deeper moves: repair and reroute vs. single-value walk

**Goal.** Test whether moves that change 2–3 values at once beat a single-value walk under the same time budget. The single-value walk is our own implementation of the classic move: add one value related to at least two pairs of V, then drop what becomes redundant.

## What was built

* `mitm.py` · vectorised meet-in-the-middle in NumPy. It builds P1 = {a op b : a, b ∈ D} (≈100k–400k entries) and finds ways to make a value u with one new value (u = w op c) or two (u = w op w′, or u = (w₁ op d) op c). Every hit is re-checked with exact integers.
* `search.py` · three move families with simulated-annealing acceptance (T = 0.35, plateau moves accepted):
  * **walk**: the baseline single-value move;
  * **repair**: remove 1–3 helpers, then repair lost values upstream-first with 1–2 new values. Unrepairable lost helpers are dropped instead;
  * **reroute**: delete the *private chain* of 1–2 targets and rebuild them from all of V (MITM first, decomposition builder second).
* Register feasibility is checked on every candidate new best. The state falls back to the last feasible set after 60 accepted moves without a feasible check.
* A new invariant test covers every move type: V stays closed, a rejected move restores V exactly, and the reported delta equals the real cost change. 6 of 6 tests pass.

## Two bugs found and fixed

1. **Undo bug.** A repair that re-derived a value it had just removed deleted that value on rollback. The invariant test caught it, and the rollback now computes V = (V − added) ∪ removed.
2. **Lost scheduling order.** The seed state was passed as an unordered set, so the scheduler's birth order became arbitrary. This was fixed *after* this benchmark ran, so the numbers below slightly understate every solver.

## Results (90 s per run, same seeds)

| Solver | Planted dev gap | Planted test gap | Real mean | **Real best** |
|---|---:|---:|---:|---:|
| Step-1 greedy (60 s) | +194% | +158% | 456 | 450 |
| walk (baseline) | +170% | +127% | 454 | 447 |
| repair only | +181% | +135% | 448 | 434 |
| reroute only | +151% | +115% | 442 | 429 |
| **deep (walk 40% · repair 20% · reroute 40%)** | **+144%** | **+98%** | **437** | **413** |

Move efficiency, summed over all runs:

| Move | Tries | Accepted | Gross instructions saved | Saved per 1,000 tries |
|---|---:|---:|---:|---:|
| walk | 97,692 | 33% | 4,462 | 46 |
| repair | 26,469 | 7% | 616 | 23 |
| **reroute** | 28,089 | 29% | 1,153 | 41 |
| reroute inside `deep` | 5,663 | 52% | 1,248 | **220** |

**Takeaways.**
* The combination clearly wins. `deep` beats the single-value walk on every suite: −29 points on the planted test set and **413 vs. 447** on the real puzzle. Reroute is the most productive move once the walk has created shared values for it to reuse.
* Pure MITM repair alone is weak. Lost 50-bit targets are almost never one or two values away from the current set.
* **Register feasibility is now the bottleneck.** About 2,200 candidate improvements per solver failed the 48-register schedule, and the walk fell back 113 times. Shorter sets keep wanting more simultaneous live values.
* The engine is still 2.2× the reference length (413 vs. 186) on the real puzzle.
