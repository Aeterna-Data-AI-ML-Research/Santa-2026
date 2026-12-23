# Santa 2026 strategy experiments

14 December 2026, Israel time

The best official score is **124,472**, submitted from notebook v19 under reference **59845842**. Six credited public rows saved seven instructions from the 124,479 checkpoint. The independent local search saved zero. Reaching 123,999 requires 473 fewer instructions. [Private Kaggle notebook](https://www.kaggle.com/code/moranzavdi/santa-2026-compact-basis-dev20) · [Kaggle submissions](https://www.kaggle.com/competitions/santa-2026/submissions)

## Kaggle submission record

| Notebook version | Strategy | Verified pilot coverage | Result on completed Dev‑20 cases | Kaggle submission | Official score |
|---|---|---|---|---:|---:|
| v7 | Portfolio validation | 1,000 of 1,000 portfolio programs | — | 59832894 | 124,482 |
| v8 | 3 · CMA-ES codebook | 16 of 20 standalone programs | 6,541 vs. 3,506 | 59833364 | 124,482 |
| v9 | 5 · Family routing | 31 of 35 standalone programs, including 16 of 20 on Dev‑20 | 6,541 vs. 3,506 | 59833416 | 124,482 |
| v10 | 1 · Learned value function | 18 of 20 standalone programs | 7,461 vs. 4,031 | 59833508 | 124,482 |
| v11 | 2 · Register-aware expert iteration | 17 of 20 standalone programs | 6,994 vs. 3,799 | 59833551 | 124,482 |
| v12 | 4 · Learned macro reconstruction | 20 of 20 starting programs replayed, 180 attempted cuts | 4,549 vs. 4,549 | 59833583 | 124,482 |
| v13 | Credited `scored_0294` rebuild | 1,000 of 1,000 portfolio programs | 4,549 vs. 4,549 | 59834760 | 124,481 |
| v15 | Credited `scored_0606` rebuild | 1,000 of 1,000 portfolio programs | 4,549 vs. 4,549 | 59836521 | 124,480 |
| v16 | Bonoron’s credited `scored_0120` rebuild | 1,000 of 1,000 portfolio programs | 4,549 vs. 4,549 | 59837023 | 124,479 |
| v17 | Six-target dependency rebuild | 1,000 programs replayed, eight search timeouts | 4,549 vs. 4,549 | — | — |
| v18 | Six-target search with precomputed exact divisibility | 1,000 programs replayed, 10 search runs across eight puzzles, zero timeouts | 4,549 vs. 4,549 | — | — |
| v19 | Credited public frontier and value-inventory audit | 1,000 programs replayed and six replaced rows audited | 4,548 vs. 4,549 | 59845842 | 124,472 |
| v20 | Shared internal-helper GPU rebuild | Local 1,000-program replay and 20 GPU arithmetic controls. Kaggle T4 run queued at last check. | 4,548 vs. 4,549 | — | — |

The Dev‑20 reference totals **4,549 instructions across 615 targets**. Each standalone comparison charges both sides for the same completed puzzles. A missing program counts as a completion failure, and the table reports its absence in the coverage column. All five experiments use whole-program construction or 20–40-node reconstruction. The competition submission contains only fully replayed programs.

Each of v8–v12 ran the named experiment and wrote `strategy_evaluation.json` alongside `submission.csv`. Before submission, the release check compared Kaggle’s CSV byte-for-byte with the locally replayed portfolio. The 124,482 CSV’s SHA‑256 is `197d7ae431512a224c3b3856fae0f02852a19d25da3c610b2c2ec151b865682e`. The credited v13 CSV’s SHA‑256 is `5e1620a68fa9f086302a20167f6d5bc2d847dfaab290022692f1358c85e35c14`.

## 3 · CMA-ES codebook tuning

The search tuned nine controls over a C++17 shared basis and quotient–remainder constructor. The controls cover radix, shared target routes, basis budget, signed digits, magnitude bands, overshoot, reuse, register pressure, and the reward for unlocking useful quotients. CMA-ES evaluated 24 profiles over three generations on 10 independent, hard practice puzzles. An additional eight practice puzzles were reserved for testing. [Nikolaus Hansen’s CMA-ES tutorial](https://arxiv.org/abs/1604.00772)

The selected profile used radix 1,380 and a 32-value basis limit. It validated six of eight held-out practice puzzles, compared with five for the fixed quick-mode control. The holdout totals are 2,537 instructions for the six tuned completions and 2,340 for the five control completions. Those totals cover different puzzle sets.

The tuned profile validated 16 of 20 Dev‑20 puzzles. The quick control validated eight. The tuned profile used about 87% more instructions than the reference across its 16 completed cases. The four remaining graphs failed to fit the 48-register schedule. This experiment tuned the existing quotient–remainder catalog in a bounded practice budget. Continued-fraction-specific tuning and a broader held-out practice run were outside this pilot. [Codebook configuration](strategies/codebook.json)

## 5 · Supervised family routing

A 51-tree random forest used target magnitudes, start sizes, close-pair density, pairwise GCDs, smoothness, and square-root clustering. It correctly classified **43 of 50** held-out practice puzzles (86%). The held-out majority baseline was 13 of 50 (26%). The five labels come from the official practice file. [Kaggle practice data](https://www.kaggle.com/competitions/santa-2026/data?select=practice_puzzles.csv)

| True practice family | Held-out cases | Correct | Scored puzzles routed to this family |
|---|---:|---:|---:|
| Independent | 11 | 11 | 243 |
| Mixed | 12 | 9 | 207 |
| Multiplicative | 10 | 9 | 238 |
| Shared | 13 | 10 | 295 |
| Tiny | 4 | 4 | 17 |
| Total | 50 | 43 | 1,000 |

The practice comparisons selected distinct profiles for the multiplicative and tiny families. Independent, mixed, and shared cases selected the CMA-ES profile. Each route uses the same constructor with its selected profile. Standalone evaluation covered Dev‑20 plus three cases from each predicted family, with no shorter replacement. The classifier was more successful at identifying the families than the available profiles were at exploiting them. Distinct exponent-vector and hidden-root solvers would require separate evaluation. [Routing configuration and full prediction list](strategies/routing.json)

## 1 · Learned value function

A legal register simulator sampled its starting sets, limits, and target counts from the practice distribution. It generated **879,788 labelled states** from 6,500 trajectories with 30–260 instructions, including 89,706 held-out states from separate trajectories. Training also used 7,258 suffix states from independently replayed practice programs. The training labels measure known legal continuation lengths. They supply upper bounds on the cost of a suffix and can overestimate the shortest possible continuation.

The 10→16→1 ReLU model used candidate magnitude, operand magnitudes, multi-target modular residuals, target scale gaps, small prime factors, exact divisibility, and a register-headroom proxy. Exported weights guided three ranked basis-search branches in C++17. The synthetic holdout MAE was **24.57 instructions**, compared with **51.73** for a constant predictor. Practice puzzles calibrated model strength before the Dev‑20 run.

The learned model completed 18 cases. A three-branch control with the model’s weight set to zero completed 16. On their 14 common completions, the learned run used **5,522 instructions** and the equal-width control used **5,512**. The learned run shortened six of those 14 relative to the control and remained above the competition reference on every scored puzzle. The matched comparison indicates that additional branch coverage contributed to the observed gain in completion. The pilot used ranked basis branches and a compact value model. A full PUCT search and an exact optimal-cost teacher are separate research steps. [Learned configuration and exported model](strategies/value.json)

## 2 · Register-aware expert iteration

Two rounds ran three pressure and seed settings on 28 independent or mixed practice puzzles. The allocator scheduled each candidate through the 48-register machine. The training target used verified suffix length plus a live-pressure penalty, and trajectory weights reflected target bits per instruction. The update admitted a practice trajectory only when it was strictly shorter than a previously completed program for that puzzle. This is a supervised expert-iteration pilot inspired by AlphaDev. [Mankowitz et al., AlphaDev](https://www.nature.com/articles/s41586-023-06004-9)

| Round | Valid rollouts | Strict practice improvements | New suffix states | Practice holdout | Dev‑20 result |
|---|---:|---:|---:|---|---|
| 1 | 80 of 84 | 26 | 8,598 | 12 of 14, 4,780 ops | 17 of 20, 6,994 ops, zero reference wins |
| 2 | 79 of 84 | 9 | 2,868 | 12 of 14, 4,780 ops | 17 of 20, 6,994 ops, zero reference wins |

On the 16 Dev‑20 cases completed by both the learned baseline and the final expert policy, the expert policy used 6,513 instructions against 6,533 for the learned baseline. The second round reproduced the first round’s measured holdout results. The practice-only training cohort was deliberately smaller than the proposed full-scale scored rollout. This pilot used expert filtering and supervised fine-tuning with measured register pressure. Policy-gradient reinforcement learning was outside its scope. [Expert configuration and exported model](strategies/expert.json)

## 4 · Learned macro reconstruction

The prototype cut 20, 28, 36, or 40 nodes at a time, using magnitude bands, dependency hubs, or long register lifetimes. It kept the safe retained graph, rebuilt cut outputs needed by the remaining program, and required at least 12 new values in any accepted shorter program. A 25-stump gradient-boosted regressor supplied a context-specific cut score. UCB allocated trials among the three cut operators. [Auer, Cesa-Bianchi, and Fischer on UCB](https://abbeel.berkeley.edu/cs287-fa09/readings/Auer%2Bal-UCB.pdf)

The scorer trained on **168 cuts across 28 practice programs**. Those cuts produced 61 distinct repair-cost labels and zero replayed instruction savings. Dev‑20 then tested **180 cuts across 20 puzzles**, 60 for each operator, with zero shorter replacements. The proposed expansion to 1,000 puzzles depended on a standalone win, so the macro evaluation stayed at pilot scale. [Frozen macro pilot and fitted cut scorer](strategies/macro.json)

## Additional whole-graph search

The search before the five strategy pilots added intermediate values that connected near-frontier program lineages and then repriced complete target dependency graphs. An 80-puzzle exact pilot found circular dependencies in every provisional model. A second exact pilot imposed valid construction orders and tested 160 puzzles. A further whole-portfolio run tested all 1,000 puzzles, generated 186,996 bridge entries across their separate catalogs, and saved zero instructions. The donor inputs included Georgy Mamarin’s public frontier index, related public history from that index, and locally generated shifted-factor alternatives. These donors contributed search inputs. The submitted portfolio did not gain any replacement from this experiment. [Georgy Mamarin’s public frontier index](https://www.kaggle.com/datasets/georgymamarin/santa-2026-two-program-lineages)

## Provenance and reproduction

The notebook credits official competition data, the arithmetic methods, and the Kaggle authors whose programs appear in the benchmark or portfolio. The three latest inherited one-instruction improvements came from goodpjw2008’s Deep Rebuild v186, v187, and v188 for `scored_0633`, `scored_0747`, and `scored_0689` respectively. Ertuğrul Özer published an identical `scored_0747` in Open Frontier v20. The notebook identifies other confirmed public matches and marks provenance we could only trace back to the earlier portfolio. [Deep Rebuild](https://www.kaggle.com/code/goodpjw2008/santa-2026-deep-rebuild-annealing-lb-124-482) · [Open Frontier](https://www.kaggle.com/code/ozertuu/santa-2026-open-frontier-lb-124-482)

Each [frozen experiment configuration](strategies/) contains the measured coverage, the launch profiles, and any exported model weights. The local training entry points are [strategy_experiments.py](strategy_experiments.py), [value_training.py](value_training.py), [learning_experiments.py](learning_experiments.py), and [macro_strategy.py](macro_strategy.py). Each accepts `--help`. To rebuild the final notebook from the workspace root, use the official scored puzzle file and the retained Dev‑20 reference.

```sh
python3 santa_dev20/build_notebook.py /path/to/puzzles.csv submission_124484.csv \
  --submission submission_124482.csv \
  --expected-score 124482 \
  --strategy santa_dev20/strategies/macro.json
```

## Comparison with Open Frontier v22

Ertuğrul Özer’s public notebook v22 exports a **124,481-instruction** portfolio. Independent exact replay verified all 1,000 programs in its downloaded output. Compared with our v12 submission, 565 programs are identical, 434 differ at the same length, and one is shorter. Of the 435 changed rows, 259 still compute the same set of numeric values. Both portfolios total 4,549 instructions on Dev‑20. [Open Frontier v22](https://www.kaggle.com/code/ozertuu/santa-2026-open-frontier-lb-124-481)

| Metric, measured with the same verifier | Our v12 portfolio | Open Frontier v22 |
|---|---:|---:|
| Verified programs | 1,000 | 1,000 |
| Total instructions | 124,482 | 124,481 |
| Dev‑20 instructions | 4,549 | 4,549 |
| Mean peak live registers | 33.92 | 35.89 |
| Puzzles peaking at 46 or more live registers | 193 | 311 |
| Puzzles peaking at exactly 48 | 144 | 258 |

The entire score gain is `scored_0294`, which went from 139 to 138 instructions. The replacement creates 67 numeric values absent from our program and discards 68 it used. Its peak live register count rises from 39 to 42. It is an exact match for the program in goodpjw2008’s Deep Rebuild v189. Comparing Deep Rebuild v188 with v189 also isolates this row as the only change. [Deep Rebuild v189](https://www.kaggle.com/code/goodpjw2008/santa-2026-deep-rebuild-annealing-lb-124-481)

Open Frontier runs a portfolio audit. It loads precomputed programs, tracks producer dependencies and live-register occupancy, and replays the exported CSV. Its summary describes an offline search stack with coupled-cone destruction, register snapshots, multi-step lookahead, free-order HiGHS MILP, and GPU meet-in-the-middle bridge generation. The verification code in the notebook does not run those engines or attribute the one-step gain to a particular engine. Our v12 runs a bounded macro-reconstruction pilot in the notebook before recording search results. Its submitted CSV also comes from a frozen portfolio. [Open Frontier v22](https://www.kaggle.com/code/ozertuu/santa-2026-open-frontier-lb-124-481)

The principal methodological differences are register snapshots and scheduling inside the offline rebuild loop, and MILP selection across solver traces. Our nearest tests rebuilt 20–40-node regions around a retained graph, scheduled the candidate afterward, and pooled recipes in a separate whole-graph search. Open Frontier reports one repeated live value in `scored_0450`. Both portfolios use the identical 257-instruction program on that puzzle, and the repeated value alone cannot establish that a 256-instruction schedule fits in 48 registers.

## Register snapshots and MILP

The v13 portfolio replaces only `scored_0294` with the 138-instruction program downloaded from goodpjw2008’s Deep Rebuild v189. Ertuğrul Özer’s Open Frontier v22 published the same instruction sequence. The other 999 rows stay with our v12 portfolio. The independent verifier replayed all 1,000 rows, and Kaggle scored submission **59834760** at **124,481**. [Deep Rebuild v189](https://www.kaggle.com/code/goodpjw2008/santa-2026-deep-rebuild-annealing-lb-124-481) · [Open Frontier v22](https://www.kaggle.com/code/ozertuu/santa-2026-open-frontier-lb-124-481)

The search uses the exact snapshot of the 48 registers at each cut. It can keep the existing prefix and suffix, rebuild a tail, or reconstruct the entire program. Every attempted region has at least 25 instructions. The MILP selects recipes from the incumbent, donor programs, and newly generated bridges. A candidate must produce the region’s targets and restore the physical registers that the suffix reads. A shorter candidate also has to introduce at least 12 numeric values absent from the original whole program.

The free-order model uses rank constraints for acyclic dependencies. The fixed-order model introduces new values into a feasible incumbent order and constrains the live-register count at interior checkpoints. The local follow-ups used beam search and CP-SAT to explore scheduling after a shorter arithmetic graph failed the first allocator. Every proposed replacement requires exact replay of the full patched program before it can enter the portfolio. [HiGHS documentation](https://ergo-code.github.io/HiGHS/stable/) · [OR-Tools scheduling implementation](https://github.com/google/or-tools/blob/stable/ortools/sat/python/cp_model.py)

| Local run | Puzzles inspected | Snapshot attempts | Replay-verified savings |
|---|---:|---:|---:|
| Free-order rank-constrained pilot | 64 | 320 | 0 |
| Fixed order with live checkpoints | 88 | 528 | 0 |
| Full portfolio sweep | 1,000 | 3,626 | 0 |
| Alternate equal-length Open Frontier lineages | 175 | 1,199 | 0 |
| Free order with required intermediate consumers | 96 | 384 | 0 |
| Exact and beam scheduling follow-ups on `scored_0450` | 1 | 13 | 0 |
| Total attempts across runs | | **6,070** | **0** |

Thirteen shorter acyclic incumbents came from repeated searches on `scored_0450`. None produced a legal 48-register program in the allocation and beam trials. All seven CP-SAT calls reached their time budgets with an unknown result. These outcomes leave scheduling feasibility open. The supplied `scored_0294` positive control reproduced the known 139→138 change with 67 new values and a 46-live-register schedule. That control supplied the known replacement recipes and measures the verifier, MILP and allocator together.

The donor catalogs used Deep Rebuild, Open Frontier, Georgy Mamarin’s public frontier index and its historical candidates, and the workspace’s shifted-factor alternatives. Version 14 contains an eight-puzzle reproducible sample and the positive control, alongside the verified 124,481 scoring CSV. The [frozen snapshot configuration](strategies/snapshot.json) includes each local arm’s settings and aggregate solver counters. [Public frontier index](https://www.kaggle.com/datasets/georgymamarin/santa-2026-two-program-lineages)

Kaggle v14 finished all 32 snapshot attempts in its eight-puzzle sample with zero accepted savings. Its positive control reproduced the 139→138 change, and its exported CSV matched the officially scored v13 file byte-for-byte.

To rebuild the v14 notebook from the workspace root, use the official scored puzzle file.

```sh
python3 santa_dev20/build_notebook.py /path/to/puzzles.csv submission_124484.csv \
  --submission submission_124481.csv \
  --expected-score 124481 \
  --strategy santa_dev20/strategies/snapshot.json
```

## Standalone register-native free-divisor constructor

The independent C++17 constructor completed **20 of 20 Dev‑20 puzzles** in **7,282 instructions**. That is **2,733 above** the fixed 4,549-instruction reference. On the 18 cases v10 completed, the new constructor used **6,408 instructions**, saving **1,053** relative to v10’s 7,461. The new constructor beat the portfolio reference on zero puzzles and missed the strict 5,000-instruction gate. The implementation runs as a separate local pilot. [Per-puzzle results, instruction accounting, and audit](free_divisor_results/report.md)

## Comparison with Open Frontier v23

Independent replay verified all 1,000 programs in Open Frontier v23 at **124,480 instructions**. Compared with v22, the new export changes only `scored_0606`, from **147 to 146 instructions**. The replacement uses 35 new numeric values relative to v22, or 34 relative to our v13 program, which differs from the previous public program at the same length. Its peak live register count is 46, compared with 39 for our program. The downloaded Open Frontier v23 and Deep Rebuild v190 portfolios have identical instruction sequences for all 1,000 puzzles. [Open Frontier v23](https://www.kaggle.com/code/ozertuu/santa-2026-open-frontier-lb-124-480) · [Deep Rebuild v190](https://www.kaggle.com/code/goodpjw2008/santa-2026-deep-rebuild-annealing-lb-124-480)

The audit and export code matches v22 in the supplied notebook text. Version 15 imports only `scored_0606` from Deep Rebuild v190. The notebook replayed all 1,000 programs, and its exported CSV matched our locally verified file byte-for-byte. Kaggle scored notebook submission **59836521** at **124,480**. The CSV’s SHA‑256 is `a6181cdbafc464845550d5f13e65dcb87ea1bf2796896d942bd6a879fdaeed1e`. The Dev‑20 reference totals 4,549 instructions.

## Comparison with Open Frontier v24

Exact replay verified **124,479 instructions** in the Open Frontier v24 export. The only length change from the previous public release or from our v15 portfolio was `scored_0120`, down from **174 to 173**. Relative to our row, the new program adds 33 numeric values, removes 34, and raises peak live registers from 42 to 48. Dev‑20 still totals 4,549 instructions.

**Bonoron (minoriendou) documented the discovery**, using a row by liuyfu distributed in Ishan Karnick’s public portfolio. The replacement is an instruction-for-instruction match in Bonoron’s output, Sefa Çiçek’s HYPERWALK v260, Open Frontier v24, and goodpjw2008’s Deep Rebuild v191. Deep Rebuild’s release history records a public merge with zero new savings of its own for that version. [Bonoron’s six-target rebuild](https://www.kaggle.com/code/minoriendou/santa-2026-124-479-six-targets-one-step-saved) · [Open Frontier v24](https://www.kaggle.com/code/ozertuu/santa-2026-open-frontier-lb-124-479) · [Deep Rebuild v191](https://www.kaggle.com/code/goodpjw2008/santa-2026-deep-rebuild-annealing-lb-124-479)

The search traced actual register producers to find six targets with 45 instructions exclusive to their group. It kept two branches and rebuilt four, ordering the rebuild so that an earlier target supplied values needed by a later one. Alternative recipes exposed 120 additional values in the retained graph. Expanding the last search from 2,800 to 42,000 offsets yielded three candidates that scheduled at 173 steps. Two earlier differences each supplied two later instructions, allowing the final construction to add ten values and remove three earlier operations. The winning program reached 48 live values at one instruction. [Bonoron’s six-target rebuild](https://www.kaggle.com/code/minoriendou/santa-2026-124-479-six-targets-one-step-saved)

The visible release cadence comes from several notebooks absorbing the same verified row. Open Frontier’s 1.09-second benchmark measures replay of the finished 1,000-row portfolio. Bonoron reports an offline GPU search and gives the offset-search counts, while leaving its duration unspecified. [Open Frontier v24](https://www.kaggle.com/code/ozertuu/santa-2026-open-frontier-lb-124-479) · [Bonoron’s six-target rebuild](https://www.kaggle.com/code/minoriendou/santa-2026-124-479-six-targets-one-step-saved)

Notebook v16 imported only `scored_0120` from Bonoron’s output. The Kaggle run replayed all 1,000 programs and exported a byte-for-byte match to the locally verified CSV. Kaggle scored submission **59837023** at **124,479**. The CSV’s SHA‑256 is `7f962cde7753ea47d9269a333c977b8390b96a1294255276b68137cc4291c825`.

## v17–v18 · Six-target dependency rebuild

Bonoron (minoriendou) published the six-target method and the 174-to-173 `scored_0120` result, using liuyfu’s starting program distributed by Ishan Karnick. This experiment implements the published selection and sharing ideas in a CPU C++17 solver. It uses the existing Python register scheduler and exact calculator replay, with independent candidate generation and ranking. Bonoron’s publication describes the offline GPU search and publishes the resulting register program. [Bonoron’s six-target rebuild](https://www.kaggle.com/code/minoriendou/santa-2026-124-479-six-targets-one-step-saved) · [Ishan Karnick’s v1649 portfolio](https://www.kaggle.com/datasets/ishankarnick/santa-2026-frontier-programs/versions/1649)

The solver traces the actual producer for each register read. It ranks groups of six targets by how many instructions serve only those six, then selects two branches to retain while reconstructing the other four. It tries exact arithmetic on retained values and intermediate values exposed by alternate recipes. Each completed target adds values to the next search stage. The wide profile tests up to 42,000 sampled offsets in late stages. The paired profile evaluates two retained recipes that can share the same new operand. The solver recomputes the useful dependency closure across all targets and rejects circular recipes. Any shorter result must fit 48 registers, create at least 12 values absent from the incumbent, change the dependencies of at least four targets, and pass exact replay. [C++17 search](six_target.cpp) · [Dependency selection and validation](six_target_rebuild.py)

| Local profile | Puzzles screened | Eligible puzzles | Four-target cuts | Completed rebuilds | Admitted to reconciliation | Verified savings |
|---|---:|---:|---:|---:|---:|---:|
| Full portfolio screen | 1,000 | 265 | 784 | 1,490 | 397 | 0 |
| Wide offsets | 66 | 66 | 396 | 1,134 | 287 | 0 |
| Shared-intermediate pairs | 23 | 23 | 138 | 552 | 286 | 0 |
| Expanded wide offsets after the v18 update | 265 | 265 | 1,060 | 3,024 | 803 | 0 |

The full screen used seed `20261214`, three groups per row, one retained pair per group, two reconstruction passes, and a 20-instruction minimum cut. The wide profile took the highest-cut cohort from this screening configuration plus `scored_0120`. It tried two retained pairs and three passes per group, with a 16-instruction minimum cut. The shared-pair profile used the closest wide candidates plus historical cases, with seed `20261215`, four passes, and a 320-factor sample. After the v18 update, the expanded profile tried wide offsets on all 265 eligible puzzles with seed `20261218`, two groups per row, two retained pairs per group, three passes, and a 200-factor sample. The full screen had a 30-second process cap and the other profiles had 55 seconds per case. All four local profiles finished with zero timeouts. [Run settings, per-puzzle results, input checksums, and donor source IDs](strategies/six_target.json)

Across **2,378 cuts**, **6,200** trial rebuilds recovered all four removed targets. Reconciliation required at least 12 new values and a raw graph within 12 instructions of the incumbent. The search recorded **1,418** dependency-closure reductions within its candidate graphs. The closest candidates tied the incumbent in the arithmetic graph on seven puzzles: `scored_0249`, `scored_0285`, `scored_0369`, `scored_0374`, `scored_0450`, `scored_0612`, and `scored_0992`. These are graph lengths before register scheduling. The arithmetic search produced zero shorter graphs under these budgets. The group rank cap and sampled factors and offsets limit coverage.

The historical control replays both `scored_0120` rows, recovers a 45-instruction six-target group on the earlier 174-instruction row, and verifies Bonoron’s published 173-instruction row. Relative to the earlier public row, the winning graph uses 28 new values and changes seven target dependency cones. Both programs reach a peak of 48 live registers. This replay counts separately from the search. [Earlier public row in Open Frontier v23](https://www.kaggle.com/code/ozertuu/santa-2026-open-frontier-lb-124-480) · [Bonoron’s 173-instruction row](https://www.kaggle.com/code/minoriendou/santa-2026-124-479-six-targets-one-step-saved)

Ertuğrul Özer’s Open Frontier v24 and Georgy Mamarin’s public lineage bank supplied alternate donor graphs. The paired profile also used goodpjw2008’s Deep Rebuild v191. The configuration records each eligible bank row’s source ID and the Kaggle fixture credits its frozen donors by puzzle ID. The competition CSV uses the v16 portfolio. [Open Frontier v24](https://www.kaggle.com/code/ozertuu/santa-2026-open-frontier-lb-124-479) · [Georgy Mamarin’s lineage bank](https://www.kaggle.com/datasets/georgymamarin/santa-2026-two-program-lineages) · [Deep Rebuild v191](https://www.kaggle.com/code/goodpjw2008/santa-2026-deep-rebuild-annealing-lb-124-479)

The first Kaggle run, v17, replayed all 1,000 programs and exported a byte-for-byte match to the 124,479 CSV. All eight search cases hit the 55-second process cap. Version 18 replaced repeated integer division in the inner loop with an exact test that precomputes a modular inverse for each trial factor. The test matched ordinary division on 14,190,208 comparisons covering small integers, exact multiples, powers of two, and random 64-bit values. The updated notebook uses two workers, screens eight cases at 2,800 offsets, and reruns two cases at 42,000 offsets. [Private Kaggle notebook](https://www.kaggle.com/code/moranzavdi/santa-2026-compact-basis-dev20)

Kaggle completed v18 across all ten search runs with zero timeouts. It evaluated 18 cuts, recovered all four targets in 36 trial rebuilds, replayed the historical control, and found zero shorter programs. Its `submission.csv` passed independent replay and matched the 124,479 checkpoint byte for byte. The official submission record therefore stays at v16, reference **59837023**. [Private Kaggle notebook](https://www.kaggle.com/code/moranzavdi/santa-2026-compact-basis-dev20) · [Kaggle submissions](https://www.kaggle.com/competitions/santa-2026/submissions)

Run the screen with the official scored `puzzles.csv` and the two public donor inputs. The frozen configuration records the settings and puzzle IDs for the wider profiles.

```sh
python3 santa_dev20/six_target_rebuild.py puzzles.csv submission_124479.csv /tmp/santa-six-target \
  --donor "$SANTA_OPEN_FRONTIER_CSV" --donor "$SANTA_PROGRAM_BANK_CSV" \
  --groups 3 --passes 2 --shifts 2800 --keep-pairs 1

python3 santa_dev20/build_notebook.py puzzles.csv submission_124484.csv \
  --submission submission_124479.csv --expected-score 124479 \
  --strategy santa_dev20/strategies/six_target.json
```

## v19 · Public frontier and the search levers behind it

CYPHERION’s *Santa’s not real* embeds a 124,473 CSV credited to goodpjw2008’s Deep Rebuild and its upstream contributors. Independent replay verified the archive checksum and all 1,000 programs. Five shorter rows account for all six instructions saved against our 124,479 checkpoint. The current Deep Rebuild export scores 124,472. Its shipped `public_frontier.csv` still scores 124,473 and differs in length from `our_programs.csv` only on `scored_0319`, the author’s additional one-instruction result. We kept the other 994 rows from our existing portfolio. [CYPHERION’s write-up](https://www.kaggle.com/code/eldlabl0/santa-s-not-real) · [Deep Rebuild](https://www.kaggle.com/code/goodpjw2008/santa-2026-deep-rebuild-annealing-lb-124-472) · [Deep Rebuild’s public dataset](https://www.kaggle.com/datasets/goodpjw2008/santa-2026-dag-lns-programs)

| Puzzle | Old → new instructions | New values | Target cones with new dependencies | First-layer / all new values | Source used |
|---|---:|---:|---:|---:|---|
| `scored_0139` | 164 → 163 | 36 | 28 | 23 / 36 | Pasted Deep Rebuild 124,473 archive |
| `scored_0268` | 182 → 181 | 33 | 24 | 24 / 33 | Pasted Deep Rebuild 124,473 archive |
| `scored_0319` | 199 → 198 | 29 | 30 | 27 / 29 | Deep Rebuild 124,472 |
| `scored_0415` | 143 → 141 | 53 | 29 | 28 / 53 | Pasted Deep Rebuild 124,473 archive |
| `scored_0638` | 249 → 248 | 30 | 31 | 26 / 30 | Pasted Deep Rebuild 124,473 archive |
| `scored_0774` | 258 → 257 | 7 | 2 | 3 / 7 | Pasted Deep Rebuild 124,473 archive |

The earlier six-target screen’s 20-instruction cut minimum omitted `scored_0139` and `scored_0415`. Those two later supplied three of the archive’s six saved instructions. Four of the five replacements changed dependencies in 24–31 target cones. In the six-row comparison including `scored_0319`, every old computed value is mandatory within the old value inventory. The audit enumerates all legal producers and propagates reachability with each value banned in turn. It certifies that a cheaper result for those rows must introduce new values. With the winning values supplied as a retrospective control, discovering all of them from the old inventory takes two to four layers. It does not measure how quickly a live search will find those values. [Audit code](frontier_audit.py) · [Per-puzzle results and source checksums](strategies/frontier_levers.json)

Deep Rebuild’s main reported lever is cutting around an internal helper, including its exclusively used dependencies, and rebuilding that helper so all downstream targets can reuse the new construction. Its GPU search enumerates two-depth splits and nested Horner-like expressions. It credits Nagi and xinzex for those search shapes. The author describes the newer CUDA search and publishes the earlier CPU Triwalk build. Our six-target search selected output branches and sampled shifted products. Its acceptance gate also required 12 new values and four changed target cones, which would exclude a candidate shaped like `scored_0774`. The benchmark gates were applied to our own search results. The portfolio update credits all six verified public imports, including that smaller two-cone change. [Deep Rebuild](https://www.kaggle.com/code/goodpjw2008/santa-2026-deep-rebuild-annealing-lb-124-472) · [Nagi’s lateral rebuild](https://www.kaggle.com/code/nagendraadisesha/santa-2026-gpu-d2-lateral-rebuild-lb-125-190) · [xinzex’s Cross Cone Cascade](https://www.kaggle.com/code/xinzex/santa-2026-cross-cone-cascade-lb-125-061)

We applied the write-up’s family-and-length ranking to Georgy Mamarin’s archived frontier. The training interval went from 124,530 to 124,509. The later holdout went from 124,509 to 124,485. We used 50-instruction bands and shrank each family-band mean toward the global mean with weight 20. The top 100 captured six of the 24 later savings, compared with four for longest-first. This is a historical ranking result. [Georgy Mamarin’s frontier archive](https://www.kaggle.com/datasets/georgymamarin/santa-2026-two-program-lineages)

We also ran Victor Barbarich’s published value-set LNS v3 from Aleksei Provorov’s *Cut & Regrow* notebook. It can cut internal helpers and walk across equal-length states. Twelve recent or ranked puzzles and 12 longest-first controls each received 18 seconds per process. The two cohorts made 176,512 and 59,176 iterations respectively and produced zero new replay-valid improvements. One shorter value set on `scored_0450` failed the independent register schedule. A candidate entering the submission had to fit 48 registers, beat the scored row, introduce at least 12 new values, and change at least four target cones. [Cut & Regrow](https://www.kaggle.com/code/leoprovorov/cut-regrow-value-set-search-santa-2026) · [Victor Barbarich’s value-set research](https://www.kaggle.com/code/viktorbarbarich/100k-is-probably-out-of-reach-trying-to-prove-it)

The paired follow-up used goodpjw2008’s published CPU `triwalk.cpp` on ten 110–210-instruction puzzles. Each received 15 CPU seconds from the incumbent and 15 from a distinct lineage with at least ten different values. Seven alternate seeds tied the incumbent and three cost one extra instruction. The public engine shortened zero seeds in either arm. The evidence records the exact flags, lineage sources and engine logs. [Deep Rebuild’s public CPU engine](https://www.kaggle.com/datasets/goodpjw2008/santa-2026-dag-lns-programs) · [Per-run evidence](strategies/frontier_levers.json)

Kaggle v19 replayed all 1,000 programs, reproduced the six structural audits, and exported the verified CSV byte for byte. Kaggle scored linked submission **59845842** at **124,472**. The frozen 124,473 archive has SHA‑256 `8a67285efc5e404f76ba14425a8ef371bc8feab058367ae4cded9da80098d697`. The merged 124,472 CSV has SHA‑256 `7e4b81978016a1e8e57c82660db35a972188b61c8d33b440d7506ea31946d984`. [Private Kaggle notebook](https://www.kaggle.com/code/moranzavdi/santa-2026-compact-basis-dev20) · [Kaggle submissions](https://www.kaggle.com/competitions/santa-2026/submissions)

## v20 · GPU reconstruction of shared internal helpers

This experiment follows the two rebuild shapes documented by goodpjw2008. Nagi’s two-depth split constructs each operand of a shared internal helper from at most two operations over the retained values. xinzex’s nested Horner chain works backward twice from the helper before querying the same two-operation inventory. We implemented both shapes independently. Local runs use Apple Metal and the notebook uses CUDA. We use an exact open-addressed index of recipe IDs, so each hit can be recovered and checked with integer arithmetic. [Deep Rebuild](https://www.kaggle.com/code/goodpjw2008/santa-2026-deep-rebuild-annealing-lb-124-472) · [Nagi’s GPU D2 Lateral Rebuild](https://www.kaggle.com/code/nagendraadisesha/santa-2026-gpu-d2-lateral-rebuild-lb-125-190) · [xinzex’s Cross Cone Cascade](https://www.kaggle.com/code/xinzex/santa-2026-cross-cone-cascade-lb-125-061)

The solver selects a non-target value and follows its exact consumer graph. A cut removes the value’s producer and ancestors with no surviving consumer. The arithmetic boundary excludes descendants of the cut until they can be independently reconstructed. After searching the two shapes, the CPU rebuilds the union of the target dependency cones and tries to replace retained producers with alternatives that consume the new values. The longer profile also walks through equal-length or one-instruction-longer graph states. A scored replacement must be shorter, replace at least five computed values in its seed, create at least two new values, use at most 48 registers, and pass independent whole-program replay. [Graph search](shared_helper.py) · [GPU kernels](shared_helper_gpu.kernels) · [Metal host driver](shared_helper_metal.mm)

Twenty arithmetic controls recovered the same **3,137 exact matches** with Apple Metal and the CPU reference, including 2,457 splits and 680 Horner chains. A constructed example with four targets sharing helper 61 shortened from **11 to 7 instructions** and replayed with six live registers. The historical control searched the six earlier rows whose successor programs account for the seven previously imported savings. It tried **128 cuts** and recovered none of those improvements within the test budget. This historical run received the earlier programs only.

The first live sweep screened all 1,000 official puzzles at the **124,472** checkpoint. It tested 163 cuts on 105 eligible rows, enumerated about 333 million retained-value and one-operation-value pairs, and found no shorter programs. The first sweep required a cut of at least five producers. The wider search starts with cuts as small as three producers and keeps the five-removed-value requirement when scoring the final cumulative result. [Frozen notebook settings](strategies/gpu_shared_helper.json)

| Live Metal profile | Puzzles screened | GPU cut attempts | Value pairs | Shorter valid programs |
|---|---:|---:|---:|---:|
| Fixed private cones | 1,000 | 163 | 332,676,653 | 0 |
| Shared reuse and equal-length walks | 1,000 | 5,410 | 18,623,650,850 | 0 |
| Distinct near-frontier seeds | 80 | 964 | 2,516,177,687 | 0 |
| Retained private anchors | 68 | 1,646 | 8,465,235,422 | 0 |

The four live profiles tried **8,183 cuts** and processed **29.94 billion value pairs**. They accepted 1,250 intermediate walk moves and produced zero shorter graphs that met the structural acceptance criteria. The alternate-seed profile used programs at most two instructions longer than the incumbent with at least 12 different values. The retained-anchor profile kept one useful private subcone for an additional trial. Recovering alternate old values within the surviving inventory supplied zero additional values in the two profiles that enabled it. The GPU index recorded zero probe overruns. The host cap left 1,233,114 reported matches unreviewed across the four profiles, and the scope and candidate sampling limit the search space. [Per-puzzle results, search settings, and alternate lineage credits](strategies/gpu_shared_helper.json) · [Georgy Mamarin’s public lineage bank](https://www.kaggle.com/datasets/georgymamarin/santa-2026-two-program-lineages)

Kaggle saved v20 to the existing private notebook with a T4 accelerator. Its stored source matched the local package. The notebook’s CPU reference path replayed the score export locally and matched the official 124,472 CSV byte for byte. The Kaggle CUDA run remained queued at the final check. All four live local profiles produced the same export, so the official score remains under v19 submission **59845842**. [Private Kaggle notebook](https://www.kaggle.com/code/moranzavdi/santa-2026-compact-basis-dev20) · [Kaggle submissions](https://www.kaggle.com/competitions/santa-2026/submissions)

For a local Metal reproduction, run the command below with the official `puzzles.csv`. The settings and case IDs for each measured profile are recorded in the evidence file. The same search accepts `--backend cuda` on a host with CuPy and a CUDA accelerator.

```sh
python3 santa_dev20/shared_helper.py puzzles.csv submission_124472.csv /tmp/santa-shared-helper \
  --backend metal --one-cap 20000 --cuts 6 --rounds 3 --raw-slack 1
```

## v21 · Can a new solver replace HYPERWALK on scored_0345?

**Use the new solver for a weak starting program. Keep HYPERWALK available for near-frontier searches.** The new solver beat both HYPERWALK configurations on all five paired seeds from 450 instructions. Only HYPERWALK improved the 198-instruction checkpoint. Neither engine improved the 186-instruction program used in our submission. These results apply to one development puzzle.

### What the solver changes

The new [C++ engine](../elfsearch/residual.cpp) takes the same puzzle and register program as HYPERWALK. For long inputs it can discard the entire construction, generate a fresh dictionary from the four starts, and keep a short window of intermediate values as it builds all 32 targets. The restart threshold is seven instructions per target. This enables full restarts at 450 and leaves the joint branch search active at 198 and 186. No later solution is supplied to an earlier case.

The joint search removes two to six target branches at once, tracing backward to preserve the helpers still needed elsewhere. It tests floor and ceiling quotients for each proposed multiplier and tries to recover the quotient and signed remainder from a common arithmetic index. A reverse pass can change producers to reuse values already needed by another goal. The solver tries multiple dependency orders, releases registers on the last read and checks every scheduled program. It may explore candidates up to two instructions above its current best. Each improving result must displace at least five old values and introduce at least two. The best 282-step result displaced 408 and introduced 240 relative to the greedy input. It used all 48 registers. No contiguous instruction window was optimized.

### Paired experiment

The puzzle came from the [existing local benchmark](../elfsearch/reports/step1.md). The 450-step input was its shortest greedy construction. The 198-step row was from `frontier_20nov.csv` in [goodpjw2008’s archive](https://www.kaggle.com/datasets/goodpjw2008/santa-2026-dag-lns-programs). The 186-step current row came from submission **59845842**. Its original authorship is unverified. The structural search draws on the local compact-basis work and [Bonoron’s group rebuild](https://www.kaggle.com/code/minoriendou/santa-2026-124-479-six-targets-one-step-saved). [Sefa Çiçek’s HYPERWALK C++20 engine](https://www.kaggle.com/datasets/sefacicek46/santa-2026-hyperwalk-programs-127988) supplied the actual comparator and program interchange format. Its Apache-2.0 source was compiled unchanged. The new engine was independently implemented.

The [runner](../elfsearch/compare.py) used Apple Clang 17 with `-O3 -std=c++20 -march=native` for every engine. Each process received one identical case, no external variants, and an eight-second request. Runs used seeds 101–105 in rotating engine order. The faster HYPERWALK configuration used 3 scheduler attempts with 2,000 iterations each, compared with 18 and 120,000 in the published configuration. Each candidate passed both the local Python referee and the portfolio verifier. An unscheduled set earned no credit. The figures below show median and best, with lower counts preferred.

| Starting program | New solver | HYPERWALK | HYPERWALK with faster scheduler |
|---|---:|---:|---:|
| Greedy, 450 | **291 / 282** | 411 / 373 | 407 / 392 |
| Nov 20, 198 | 198 / 198 | **198 / 197** | 198 / 198 |
| Submitted, 186 | 186 / 186 | 186 / 186 | 186 / 186 |

Separate cases and longer trials overlapped, so CPU contention varied. Requested times exclude compilation. On the greedy input, the new solver took 8.04–8.26 seconds and standard HYPERWALK took 9.13–14.15 seconds including completion of in-flight work. HYPERWALK’s lone 197-step historical result introduced 32 values and displaced 33. Across the five corresponding live trials both solvers returned the existing 186-step row.

**Longer check.** With seed 206 and 60 seconds requested per engine, the 450-step input reached 283 with the new solver, 375 with standard HYPERWALK and 359 with its faster scheduler. The corresponding wall times were 60.26, 61.27 and 60.30 seconds. All three stayed at 186 on the submitted program. An exploratory [two-stage run](../elfsearch/handoff.py) split the same requested budget into eight seconds for reconstruction followed by 52 seconds of standard HYPERWALK. It went from 450 to 295 to 289 in 62.10 seconds overall. That was six steps longer than reconstruction alone. A single run cannot establish the best time split.

### Reproduce and inspect

The [frozen study](strategies/residual.json) contains exact inputs, source checksums, logs, timings, both stages of the follow-up and all 51 independent outputs. [Best greedy-start program](../elfsearch/runs/0345_best_restart.json) · [Independent regression checks](../elfsearch/test_compare.py). The fresh notebook comparison uses seed 207 and four seconds per process. It writes the candidates to `strategy_evaluation.json`. The verified full score export stays unchanged.

From the workspace root, download the comparator and run the comparison using the commands below. The runner checks the public source hash before compiling. Timed reruns may differ from the frozen measurements.

```sh
kaggle datasets download sefacicek46/santa-2026-hyperwalk-programs-127988 -f hyperwalk.cpp -p /tmp/santa-0345 --unzip
python3 elfsearch/test_compare.py
python3 elfsearch/compare.py /tmp/santa-0345 --seconds 8 --cases greedy nov20 live --out /tmp/santa-0345/short.json
python3 elfsearch/compare.py /tmp/santa-0345 --seconds 60 --seeds 206 --cases greedy live --out /tmp/santa-0345/long.json
python3 elfsearch/handoff.py /tmp/santa-0345
```

### Kaggle validation

[Private notebook v21](https://www.kaggle.com/code/moranzavdi/santa-2026-compact-basis-dev20) completed on CPU. All 35 downloaded cells matched the local source. With seed 207 and a four-second request, Kaggle shortened 450 to **303** with the new solver and **403** with HYPERWALK. The processes took 4.05 and 7.08 seconds respectively. Both stayed at 198 and 186 on the other inputs. The same notebook ran locally and reached 286 and 382 from 450. All six [Kaggle trial outputs](../elfsearch/runs/0345_kaggle_v21.json) passed both independent referees after download. The 1,000-row CSV replayed at **124,472** and matched the submitted file byte for byte. No competition submission was made for the tie. Submission **59845842** remains the scored reference.

## v22 · Six-phase learned search on scored_0345

[Detailed report with all results](../elfsearch/six/REPORT.md) · [Reproduction guide](../elfsearch/six/README.md) · [Frozen experiment](strategies/six_phase.json) · [Private Kaggle notebook](https://www.kaggle.com/code/moranzavdi/santa-2026-compact-basis-dev20)

The strongest weak-start method was a population of whole programs with a neural multiplier proposal. On scored_0345, it reached a **279-step median** in three five-second trials starting at 450, versus 292 for v21 and 406 for HYPERWALK. One 24-second trial reached **275**. All local focus trials that started at 198 or 186 tied those inputs. The mixed engine recovered three historical steps in the 50-case benchmark. No improvement transferred to the scored portfolio.

| Phase | Result |
|---|---|
| 1. Historical comparison | 50 chronological pairs with 788 known later savings. HYPERWALK recovered one and v21 recovered zero in this screen. |
| 2. Attempt collection | 100,000 training attempts and 8,000 validation attempts. Only one of 50,000 historical training attempts improved. |
| 3. Learned ranking | On fresh validation inputs, 304 winning selections in 380 groups of ten versus 248 for a heuristic. Median 288 from 450. |
| 4. Population and crossover | Population alone reached 291. With HYPERWALK, it recovered one step each on earlier versions of scored_0664, scored_0826 and scored_0159. |
| 5. Neural and adaptive variants | Neural multipliers reached 279, graph screening 280 and the online operator policy 287. A follow-up historical classifier selected more feasible moves and fewer per second. |
| 6. Full scans | Both profiles screened all 1,000 rows. Each entered the search loop on 986. Neither shortened a current program. |

The six-phase experiment uses [Sefa Çiçek’s HYPERWALK](https://www.kaggle.com/datasets/sefacicek46/santa-2026-hyperwalk-programs-127988) for the comparator and the mixed searches, [goodpjw2008’s November archive](https://www.kaggle.com/datasets/goodpjw2008/santa-2026-dag-lns-programs) for historical inputs and [Bonoron’s multi-target idea](https://www.kaggle.com/code/minoriendou/santa-2026-124-479-six-targets-one-step-saved) for joint reconstruction. Current program provenance is unchanged from v19.

Kaggle v22 completed on CPU. Its 36 cells matched the local source, it replayed 111 frozen focus trials and it ran 33 fresh trials. The best one-second Kaggle result from 450 was 290. Every engine tied at the stronger starts. The exported CSV replayed at 124,472 and matched the scored file byte for byte. No duplicate submission was made. Submission **59845842** remains the reference.

<!-- session3h start -->
## v23 · Adaptive search on the 124,472 portfolio

**Verified result.** All 1,000 rows replayed at **124,472**. The search saved **0** instructions on 0 distinct puzzles against Kaggle submission 59845842. The last recorded job finished at 2026-12-14T11:17:36+02:00. The search reached 100 puzzles. The benchmark from the earlier six-phase study is separate from these results.

No replacement passed both the strict length test and the structural tests. The export is identical to the official baseline.

**What changed.** Three-parent crossover increased the rate of distinct scheduled programs in both search modes. None of the first 79,965 merges reduced graph length. We then tested new arithmetic values singly and in pairs. For the full session, 0 of 462,898 merged graphs were shorter than the current best before scheduling. This is a diagnostic of the search and does not establish an optimum.

### Progress by review

| Through, Israel time | New jobs | Puzzles | CPU requests | GPU cuts | Job errors | Portfolio |
|---|---:|---:|---:|---:|---:|---:|
| 09:08:17 | 716 | 100 | 477,408 | 8,383 | 0 | 124,472 |
| 09:38:18 | 612 | 100 | 226,341 | 9,029 | 0 | 124,472 |
| 10:08:19 | 610 | 65 | 335,366 | 9,608 | 0 | 124,472 |
| 10:38:18 | 581 | 49 | 311,300 | 9,951 | 0 | 124,472 |
| 11:08:20 | 592 | 20 | 325,597 | 9,825 | 0 | 124,472 |
| 11:17:36 | 178 | 17 | 95,052 | 2,588 | 0 | 124,472 |

Across 3,289 jobs, the CPU requested 1,771,064 target reconstructions. The total includes 200 matched screen jobs, 901 adaptive CPU jobs and 2,188 local GPU jobs. Each row above covers one interval. A puzzle can appear in several intervals. The last interval ends when the workers finish.

### Search design and CPU results

**Design.** The 100-puzzle screen mixes ten anchor puzzles, ranked candidates and 20 random exploration cases. Both screen modes get matching seeds and up to 25 seconds per puzzle. Subsequent jobs share a bank of up to eight distinct programs per puzzle. Three search chains exchange complete scheduled programs at temperatures 0.14, 0.62 and 2.25. Each job can keep up to 32 alternatives. The four modes emphasize HYPERWALK, learned state value, neural arithmetic or joint reconstruction. The adaptive allocations and reused starts prevent a controlled head-to-head comparison after the screen.

| Search | Jobs | Puzzles | Worker min | Attempts | Rebuilt | Accepted | Delayed recoveries | Job errors | Qualifying rows |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Screen hybrid | 100 | 100 | 41.7 | 55,510 | 8,166 | 11,079 | 0 | 0 | 0 |
| Screen neural | 100 | 100 | 41.7 | 318,889 | 48,701 | 3,789 | 0 | 0 | 0 |
| Adaptive deep | 245 | 83 | 288.9 | 317,985 | 102,235 | 83,802 | 15,141 | 0 | 0 |
| Adaptive hybrid | 162 | 72 | 175.2 | 4,923 | 621 | 12,661 | 112 | 0 | 0 |
| Adaptive neural | 316 | 78 | 380.7 | 1,014,473 | 145,792 | 234,638 | 34,544 | 0 | 0 |
| Adaptive value | 178 | 79 | 186.0 | 59,284 | 8,736 | 39,098 | 169 | 0 | 0 |

Attempts count graph reconstruction requests. A rebuilt graph still needs register allocation. Accepted changes can be longer or tied. Recovery means a shorter program than an earlier state within six accepted transitions. The adaptive jobs requested 317,985 groups of 6–16 targets. Some targets may already be available after the cut. The CPU recorded 4,585 schedule failures. Worker minutes overlap across jobs.

The latest fit used 40,016 training examples and 13,579 held-out examples. Mean absolute error on the delayed reward was 0.0950 against 0.3010 for a constant prediction. Puzzle IDs divisible by five are held out of this fit, including scored_0345. The model measures later recovery and novelty, which can occur without shortening the incumbent.

### Changes tested during the session

Rates use elapsed worker minutes. Scheduled programs are deduplicated inside each job. Programs can recur in other jobs. An accepted program can tie or exceed the reference length. Shorter results count jobs that returned an eligible improvement. These comparisons include all jobs that finished under each solver revision, including jobs in progress at a review.

**Shared dependencies.** At the first review all 585 retained alternative starts tied their incumbents. We then assigned about half the new neural and deep jobs, using the seed, to try rebuilding all targets dependent on one internal value. Other jobs retained random groups. Across the assigned jobs, 56,102 such requests produced 2,411 nonempty graphs and 721 distinct scheduled candidates. The counters exclude four two-second local tests on scored_0345. Those tests all tied at 186. Both groups share the program archive. The comparison is exploratory.

| Mode | Search | Jobs | Scheduled/min | Accepted/min | Recoveries/min | Shorter results |
|---|---|---:|---:|---:|---:|---:|
| neural | Random groups | 35 | 273.1 | 164.3 | 17.6 | 0 |
| neural | Shared groups | 23 | 187.0 | 134.0 | 11.0 | 0 |
| deep | Random groups | 38 | 207.6 | 110.1 | 13.6 | 0 |
| deep | Shared groups | 39 | 80.0 | 60.2 | 2.1 | 0 |

**Three-parent crossover.** At the one-hour review, the shared-group sampler produced fewer distinct scheduled candidates per worker minute in both modes. We reverted to random groups and assigned about half the new neural and deep jobs to also try combining three complete parent programs. Each merge interleaves topological orders, deduplicates values, then selects arithmetic recipes across the combined inventory. Across 84,689 merges, 56,251 produced distinct scheduled candidates. 0 graphs were shorter before scheduling. These counts exclude the pilot. The earlier implementation is preserved locally in evolve_shared.cpp. The Kaggle cell uses the later implementation.

| Mode | Search | Jobs | Scheduled/min | Accepted/min | Recoveries/min | Shorter results |
|---|---|---:|---:|---:|---:|---:|
| neural | Control | 44 | 275.7 | 174.6 | 21.8 | 0 |
| neural | Three parents | 48 | 1,089.6 | 915.2 | 49.4 | 0 |
| deep | Control | 21 | 218.0 | 120.2 | 17.9 | 0 |
| deep | Three parents | 19 | 537.2 | 417.8 | 32.4 | 0 |

**New arithmetic helpers.** Three-parent crossover generated more scheduled candidates but no shorter graph in the first 79,965 merges. At 90 minutes we enabled it for both neural and deep search. In roughly half of the jobs, a second experiment looks for a missing value that can be computed from earlier values and reused across distinct target dependencies. It rebuilds the full target closure and reschedules it. Across 38,547 attempts, 32,936 used a new helper, 26,688 were distinct valid candidates within their jobs, and 0 had fewer steps before scheduling. Pilot runs are excluded. The source used for the earlier crossover test is preserved in evolve_union.cpp.

| Mode | Search | Jobs | Scheduled/min | Accepted/min | Recoveries/min | Shorter results |
|---|---|---:|---:|---:|---:|---:|
| neural | Three parents | 35 | 1,165.6 | 898.5 | 82.6 | 0 |
| neural | New helpers | 21 | 1,295.4 | 791.9 | 180.2 | 0 |
| deep | Three parents | 27 | 648.9 | 445.3 | 59.6 | 0 |
| deep | New helpers | 33 | 749.2 | 427.9 | 98.8 | 0 |

**Paired arithmetic helpers.** At two hours, no single helper had reduced the best graph length. The final experiment compares single-helper synthesis with an option to add two shared values jointly. Each tested pair spans at least three target dependencies and can displace an ancestor required by either original branch. We recompute the complete target closure for each pair and require two surviving uses per helper. Among 544,554 pair evaluations, 23,229 were selected for further checks, 17,983 produced distinct scheduled candidates within their jobs and 0 were shorter before scheduling. The previous implementation is preserved in evolve_single.cpp. The fresh Kaggle CPU checks below use the final solver.

| Mode | Search | Jobs | Scheduled/min | Accepted/min | Recoveries/min | Shorter results |
|---|---|---:|---:|---:|---:|---:|
| neural | Single helper | 42 | 1,320.4 | 853.6 | 179.9 | 0 |
| neural | Pair option | 38 | 1,264.0 | 736.9 | 154.3 | 0 |
| deep | Single helper | 22 | 665.1 | 386.1 | 93.0 | 0 |
| deep | Pair option | 20 | 704.6 | 398.8 | 87.1 | 0 |

### GPU results and focus puzzle

**GPU.** The separate Metal worker completed 2,188 jobs with 0 job errors. It searched 49,384 shared-helper cuts and evaluated 192,209,664,168 depth-two pairs. 1,263 starts used the CPU archive. 3,054,619 matches exceeded the return cap and 2,715 plans failed allocation. These limits leave some possibilities untested.

**GPU follow-up.** We repeated 5 capped jobs with the same starting programs and seeds, raising the match limit from 20,000 to at most 200,000. Truncation across those jobs changed from 372,122 to 0 matches. The repeats produced 0 qualifying results. All GPU counters above include the original jobs and the repeats.

**Focus puzzle.** Across 176 completed jobs, scored_0345 started from a 186-step reference. Its best eligible length was 186. The GPU searched 910 cuts on this puzzle.

| Search | Jobs | Puzzles | Worker min | Attempts | Rebuilt | Accepted | Delayed recoveries | Job errors | Qualifying rows |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Focus screen hybrid | 1 | 1 | 0.4 | 581 | 57 | 159 | 0 | 0 | 0 |
| Focus screen neural | 1 | 1 | 0.4 | 3,988 | 421 | 85 | 0 | 0 | 0 |
| Focus adaptive deep | 26 | 1 | 32.4 | 27,563 | 3,828 | 8,451 | 1,401 | 0 | 0 |
| Focus adaptive hybrid | 16 | 1 | 16.5 | 462 | 51 | 1,572 | 2 | 0 | 0 |
| Focus adaptive neural | 32 | 1 | 37.0 | 92,841 | 12,331 | 24,202 | 3,255 | 0 | 0 |
| Focus adaptive value | 17 | 1 | 17.2 | 5,283 | 716 | 4,439 | 24 | 0 | 0 |

**Validation.** Changes must introduce at least two values and displace at least five. Every proposed replacement and all 1,000 rows of the final CSV pass both ElfVM and a second independent arithmetic replay against the competition puzzles. The Kaggle export repeats the ElfVM check. Only a strict reduction can trigger a submission. The local counters and the fresh Kaggle checks cover different budgets.

**Optional Dev-20 check.** The experimental results now use a separate variable so the standalone audit remains callable. We tested the optional section locally on the release preview. All 20 programs passed both checkers at 8,190 instructions in total, against 4,549 for the frozen reference. No program won. These 20 results are separate from the competition CSV.

### Credits

**Credits.** [Sefa Çiçek’s HYPERWALK C++20 source](https://www.kaggle.com/datasets/sefacicek46/santa-2026-hyperwalk-programs-127988) supplies the comparator, interchange convention and short walks in the hybrid and refined modes. [goodpjw2008’s archive](https://www.kaggle.com/datasets/goodpjw2008/santa-2026-dag-lns-programs) supplies frontier_20nov.csv. [Bonoron’s group reconstruction](https://www.kaggle.com/code/minoriendou/santa-2026-124-479-six-targets-one-step-saved) inspired joint cuts. The new C++ extension uses the local v21 residual engine. We trained the trees with scikit-learn and the neural models with PyTorch. The notebook embeds frozen weights and executable inference code. Training and the 108,000 logged attempts are stored in the workspace.

**GPU sources.** The shared-helper experiments extend the earlier implementation inspired by goodpjw2008, Nagi and xinzex. [Deep Rebuild](https://www.kaggle.com/code/goodpjw2008/santa-2026-deep-rebuild-annealing-lb-124-472) · [Nagi’s GPU D2 Lateral Rebuild](https://www.kaggle.com/code/nagendraadisesha/santa-2026-gpu-d2-lateral-rebuild-lb-125-190) · [xinzex’s Cross Cone Cascade](https://www.kaggle.com/code/xinzex/santa-2026-cross-cone-cascade-lb-125-061)

[Detailed results](../elfsearch/session3h/REPORT.md)
### Kaggle verification · v23

[Private notebook](https://www.kaggle.com/code/moranzavdi/santa-2026-compact-basis-dev20) · [Competition submissions](https://www.kaggle.com/competitions/santa-2026/submissions)

Kaggle completed version 23 on CPU. We downloaded the source, metadata, trial results and submission CSV. The same private notebook ID 151946065 retained the competition input, pinned HYPERWALK data and all 39 tested source cells. Both local checkers replayed all 1,000 downloaded programs at **124,472**. The CSV matched the earlier official portfolio byte for byte. We skipped a duplicate submission, so version 23 has no new leaderboard score. Previous official references 59845842 and 59850222 both scored 124,472.

The notebook replayed 111 frozen trials and ran 33 fresh comparisons plus four adaptive tests on scored_0345. All 37 fresh programs passed both local checkers after download. A lower instruction count is better.

| Starting program | Fresh trials per environment | Local best | Kaggle CPU best |
|---|---:|---:|---:|
| Greedy, 450 instructions | 11 | 291 | 289 |
| Historical, 198 instructions | 11 | 198 | 198 |
| Submitted, 186 instructions | 11 | 186 | 186 |
| Submitted, four adaptive modes | 4 | 186 | 186 |

The greedy start shows that the solvers can improve a weaker program. None of the fresh trials shortened either stronger start. The timed tests can vary with the hardware. All four adaptive runs on Kaggle used at most 44 live registers.
<!-- session3h end -->
