# Santa 2026 · Six-phase search study on scored_0345

**Decision.** For a long starting program, use the population search with a learned multiplier proposal. Its median on the 450-instruction input was **279**, versus **292** for our previous solver and **406** for HYPERWALK. For the current 186-instruction row, keep the existing program. Every local focus run starting at 186 finished at 186. Both complete portfolio screens preserved **124,472**. The gap to 123,999 remains 473 instructions.

This study measures optimization of a valid starting program. The solver can restart from the puzzle’s four starting values. The 450-step control gives it a valid fallback. The 198-step and 186-step cases test whether the same methods transfer to advanced programs. The three inputs have identical puzzle rules, 32 targets and 48 registers. A tie returns the input.

## Focus comparison

Each cell shows the three individual lengths in seed order, followed by the median in bold for the first column. Seeds were 811, 812 and 813 with a five-second request per process. Lower is better. All 99 short trials passed independent replay.

| Method | Start 450 | Start 198 | Start 186 |
|---|---|---|---|
| Published HYPERWALK | 404, 406, 418 · **406** | 198, 198, 198 | 186, 186, 186 |
| Previous residual engine, v21 | 288, 292, 294 · **292** | 198, 198, 198 | 186, 186, 186 |
| Random group | 296, 305, 300 · **300** | 198, 198, 198 | 186, 186, 186 |
| Cost heuristic | 304, 282, 299 · **299** | 198, 198, 198 | 186, 186, 186 |
| Learned group ranking | 288, 287, 294 · **288** | 198, 198, 198 | 186, 186, 186 |
| Ranking + population | 283, 291, 295 · **291** | 198, 198, 198 | 186, 186, 186 |
| Population + neural multipliers | 278, 279, 283 · **279** | 198, 198, 198 | 186, 186, 186 |
| Neural multipliers + graph screening | 280, 293, 280 · **280** | 198, 198, 198 | 186, 186, 186 |
| Adaptive operator selection | 279, 287, 296 · **287** | 198, 198, 198 | 186, 186, 186 |
| Population + HYPERWALK | 297, 292, 306 · **297** | 198, 198, 198 | 186, 186, 186 |
| Follow-up with a separate short-program model | 289, 279, 304 · **289** | 198, 198, 198 | 186, 186, 186 |

The neural version beat v21 by 10, 13 and 11 instructions on the three corresponding 450-step starts. The ranking at 198 and 186 is a tie. Our earlier v21 comparison recorded a 197 from HYPERWALK on one of five different seeds. This study did not reproduce that result.

### Longer check

We used one new seed, 1921, with a 24-second request. The two 275 results share the same long-input search path. We count them as a single piece of evidence. They removed 411 original values, introduced 236, and reached 48 live registers. The result is still 89 instructions longer than the submitted row. [Verified 275-step program](best_275.json) · [All longer trials](longer/results.jsonl)

| Mode | Start 450 | Start 198 | Start 186 |
|---|---:|---:|---:|
| HYPERWALK | 402 | 198 | 186 |
| Population + HYPERWALK | 277 | 198 | 186 |
| Neural multipliers | 275 | 198 | 186 |
| Follow-up | 275 | 198 | 186 |

## Phase 1 · Freeze a historical benchmark

We chose scored_0345 because the workspace used it before this experiment. We then sampled historical programs of 140–240 instructions with at least 28 targets using seed 6171. The split has 100 training, 20 validation and 50 benchmark puzzles, including the focus puzzle only in the benchmark. We did not select rows using the improvement in their successor programs. Each search subprocess gets a single puzzle and a single starting program. The newer lengths are used in the evaluation.

All 50 historical inputs have a known shorter solution. The old programs total 9,424 and the submitted equivalents total 8,636, giving an observed historical gap of 788 instructions. The best screen recovered 3 of those 788. The gap describes later published improvements. It does not promise that the same reductions are available from the current portfolio.

| Historical screen, 1.5 seconds requested per row | Puzzles improved | Steps saved | Result out of 9,424 | Sum of process wall times |
|---|---:|---:|---:|---:|
| HYPERWALK | 1 | 1 | 9,423 | 77.1 s |
| Previous engine | 0 | 0 | 9,424 | 78.3 s |
| Tree ranking | 0 | 0 | 9,424 | 77.0 s |
| Population | 0 | 0 | 9,424 | 77.3 s |
| Neural multipliers | 0 | 0 | 9,424 | 77.7 s |
| Graph screening | 0 | 0 | 9,424 | 77.4 s |
| Adaptive selection | 0 | 0 | 9,424 | 77.2 s |
| Population + HYPERWALK | 3 | 3 | 9,421 | 76.9 s |

The mixed engine shortened scored_0664 from 206 to 205, scored_0826 from 202 to 201, and scored_0159 from 223 to 222. Their new programs introduced 26, 20 and 19 values respectively. Standard HYPERWALK also shortened scored_0664, introducing 31 values. These are historical recoveries. None improves the matching submitted program. One seed per historical row cannot establish a reliable advantage for the mixed engine.

[Fixed inputs and split](fixtures.json) · [Controls](history/results.jsonl) · [Learned variants](comparison/results.jsonl) · [Mixed engine](crossbench/results.jsonl)

## Phase 2 · Collect 108,000 labeled searches

Each training puzzle received 1,000 attempts and each validation puzzle received 400. The search removes two to six goal branches, preserves prerequisites of other targets, and rebuilds the missing values by signed quotient and remainder decompositions. A changed graph must displace at least five old values and introduce at least two. The engine schedules the resulting graph, replays its instructions, and records failed attempts. It does not optimize contiguous instruction windows.

| Split and source | Attempts | Changed graphs | Scheduled and replayed | Shorter |
|---|---:|---:|---:|---:|
| Training, historical | 50,000 | 1,923 | 1,872 | 1 |
| Training, fresh construction | 50,000 | 35,968 | 33,419 | 24,886 |
| Validation, historical | 4,200 | 141 | 137 | 0 |
| Validation, fresh construction | 3,800 | 2,910 | 2,673 | 2,007 |

The logger alternates sources when it produces a fresh program with a different length. One validation puzzle used only the old graph. The extreme difference in positive rates explains why the learned model works better on long programs. Across the 50,000 historical training attempts only 51 of 1,923 structurally changed graphs failed scheduling. Finding a cheaper arithmetic graph is the main hurdle in that sample.

The [raw archive](attempts.tar.gz) includes all 120 puzzle logs, with tab-separated attempt number, source flag, target mask, structural flag, replay flag, gain, microseconds, cut features, multiplier examples and a sample of graph edges. Each attempt is relative to its fixed input. Adding up their gains would count repeated solutions. [Feature and label generation](learn.cpp) · [Training metrics](training.json)

## Phase 3 · Learn which group to rebuild

A 64-tree gradient-boosted regressor scores 21 pre-search features, including private cost, shared ancestors, bit widths, divisibility, live pressure, span and pool size. The label is positive gain capped at 12 plus 0.12 for a legal result at most two steps longer, divided by elapsed milliseconds with a one-millisecond floor. Historical rows receive four times the sample weight.

We grouped consecutive validation attempts into sets of ten within each puzzle and source and picked one per set. The rates below divide independent positive gains by measured search time for selected attempts. They exclude ranking overhead and are diagnostic. The timed focus tests include the full search.

| Selection rule | Fresh wins out of 380 | Gross saved steps | Gross steps/s | Historical viable transitions out of 420 |
|---|---:|---:|---:|---:|
| Random | 198 | 872 | 120.3 | 8 |
| Cost heuristic | 248 | 1,637 | 148.9 | 18 |
| Learned ranking | 304 | 1,227 | 223.7 | 12 |

The heuristic maximizes removed cost less 0.13 times the group’s combined target bit count. It found larger individual wins. The tree won more frequently and selected faster searches. Both failed to shorten any validation historical row.

**Follow-up.** We trained a 48-tree classifier exclusively on historical transitions that finish within two steps of the parent. It picked 25 viable transitions versus 18 for the heuristic. It took 7.62 seconds versus 4.03, giving **3.28 versus 4.47 viable transitions per second**. In the refined engine we expanded short-input sampling to 24 plans and increased the walk time. It still tied at 198 and 186. The classifier and the longer walk were changed together, so we cannot attribute the result to either alone. [Refit](refit.py) · [Results](refit.json)

## Phase 4 · Test population search and recombination

Maintain up to 32 distinct value sets. Each candidate may spend up to three extra steps. Recombination takes the complete dependencies of up to 12 goals from a second parent and preserves the other goals from the first parent. The engine shares duplicate producers and keeps the best program. When full it favors retaining cheap, different inventories.

The population improved exploration. On the 186-step input it admitted 34 children across three runs, against two for tree ranking alone. Neither found a shorter graph. From 450, population alone worsened the median from 288 to 291. Adding short HYPERWALK searches to the population reached 32 members on the submitted case and admitted 82 children across three runs. The mixed historical screen recorded 470 walk calls and 259 crossover attempts. The three historical wins justify further testing on a larger set of seeds.

[Population and operators](policy.hpp) · [HYPERWALK integration](hybrid.hpp) · [Mixed focus results](mixed/results.jsonl)

## Phase 5 · Test neural, graph and adaptive search

**Neural candidate generation.** The network takes target size, population count of set bits, three small residues and the current pool size. A hidden layer with 24 units predicts eight multiplier width classes. It learns from 206,687 exact partial arithmetic constructions, including partial successes in failed rebuilds. On 16,464 validation examples its first choice matched 48.05%, versus 46.31% for the majority class. Its top two matched 77.96%. The engine samples actual operands from those two ranges and tests both signed residuals with integer arithmetic. On the 450-step case it evaluated 113,400 multiplier proposals across three runs and replaced 283 candidate paths. The median fell from 291 to 279. The additional probes also increase work, so this experiment does not isolate the benefit of learned ordering from the benefit of extra probes.

**Graph feasibility.** A single message-passing layer combines each node’s features with parent and child averages. Mean and max pooling feed a binary scheduler classifier. It trained on 12,650 graphs. Of 1,033 validation graphs, 953 scheduled. Validation ROC AUC was 0.918 versus 0.901 from graph size alone. The bottom-fifth threshold retained 85.7% of schedulable examples. The search always schedules a candidate that already beats the best length. It samples some low-ranked alternatives to limit false rejections. The median at 450 was 280. This model did not improve on the neural candidate generator.

**Online reinforcement learning.** We used a contextual policy-gradient bandit with five actions covering tree and heuristic selection, two neural group sizes and crossover. Context depends on steps per target. The child competes with its parent, and the largest reward goes to a new verified best. This short-horizon test reached 287 at the median from 450 and tied at 198 and 186. Full multi-episode self-play and a synthetic curriculum were outside this six-phase pilot. The sparse historical reward makes that a lower priority.

[Model training](fit.py) · [Control trials](baseline/results.jsonl) · [All learned focus trials](experiment/results.jsonl) · [Refined trials](revised/results.jsonl)

## Phase 6 · Screen all 1,000 current programs

The best weak-start mode and best historical mode each started from the same 124,472 portfolio. Fourteen tiny programs failed the minimum search size or target count. The other 986 entered each search loop. Some rows did not expose an eligible group before the cutoff.

| Profile | Seconds requested per row | Rows with a joint attempt | Joint attempts | Accepted children | New wins |
|---|---:|---:|---:|---:|---:|
| Neural multipliers | 0.32 | 927 | 185,803 | 3,392 | 0 |
| Population + HYPERWALK | 0.40 | 925 | 73,755 | 875 | 0 |

The mixed mode also made 3,453 HYPERWALK calls across 928 rows. Combined process wall times were 357.3 and 435.2 seconds. These short screens establish coverage and replay validity. They cannot rule out improvements from longer runs. On scored_0345 the short neural scan made 15 joint attempts. The mixed scan made 10 and admitted three children. Both retained 186. [Neural screen](scale/results.jsonl) · [Mixed screen](scale_hybrid/results.jsonl)

## Measurement limits and next decision

All native searches ran single-threaded with Apple Clang 17, C++20 and native optimization. Several processes ran concurrently and CPU load varied between batches. Budgets exclude compilation. Timed engines finish work already under way. Standard HYPERWALK used 20.61 seconds total on the three five-second greedy trials and the neural engine used 15.15. Identical seeds do not generate identical random moves across engines. The focus puzzle is a development case. We chose refinements after viewing earlier results. Use an untouched benchmark before claiming a general advantage.

The strongest next test would train on outcomes after several accepted transitions. A feasible program two steps longer is useful only when it leads to a later saving. Such labels could distinguish the 82 accepted mixed-engine children at 186 from the few historical paths that actually improve. For the current portfolio, the stopping decision remains unchanged.

## Credits and reproducibility

[The Santa 2026 competition](https://www.kaggle.com/competitions/santa-2026/data) supplies the official puzzle definitions. [goodpjw2008’s public archive](https://www.kaggle.com/datasets/goodpjw2008/santa-2026-dag-lns-programs) supplied frontier_20nov.csv. [Sefa Çiçek’s Apache-2.0 HYPERWALK engine](https://www.kaggle.com/datasets/sefacicek46/santa-2026-hyperwalk-programs-127988) supplied the comparator, the interchange convention and search calls in the mixed and refined variants. [Bonoron’s group rebuild](https://www.kaggle.com/code/minoriendou/santa-2026-124-479-six-targets-one-step-saved) inspired the group selection. Other implementations extend the local [v21 engine](../residual.cpp). The 450-step case came from the [earlier greedy benchmark](../runs/step1_greedy.json). The 186-step case comes from submission 59845842. Its original author is unverified.

The [reproduction guide](README.md) links the source, frozen weights and scripts. The [packaged study](../../santa_dev20/strategies/six_phase.json) contains full input programs, output programs for all improvements, flags and source hashes. Ties use their input program. All saved focus, historical and full-screen results passed exact replay with both local Python referees. Training labels use the native integer checker.

## Kaggle replication

[Version 22 of the same private notebook](https://www.kaggle.com/code/moranzavdi/santa-2026-compact-basis-dev20) completed on Kaggle CPU. All 36 downloaded cells matched the local package. The notebook replayed the 111 frozen focus results and ran 33 fresh trials with seed 1811, requesting one second per engine and starting program. The fresh trials test portability. Their budget is shorter than the main study.

| Start 450 | HYPERWALK | v21 | Random | Heuristic | Tree | Population | Neural | Graph | Adaptive | Mixed | Follow-up |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Kaggle | 424 | 312 | 303 | 309 | 296 | 290 | 290 | 290 | 299 | 312 | 290 |
| Local notebook | 409 | 303 | 301 | 300 | 291 | 293 | 297 | 298 | 295 | 298 | 297 |

All 11 modes tied at 198 and 186 on both hosts. The [Kaggle results](kaggle_v22.json) and [local rerun](local_v22.json) passed independent replay. The downloaded 1,000-puzzle submission matched the previously scored file byte for byte. Its SHA-256 is `7e4b81978016a1e8e57c82660db35a972188b61c8d33b440d7506ea31946d984`. No competition submission was made. Kaggle submission **59845842** remains the scored reference at **124,472**.
