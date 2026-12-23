# Santa 2026 · Three-hour search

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

[Machine-readable verification](remote_check.json) · [Kaggle trial records](kaggle-v23/strategy_evaluation.json) · [Verified CSV](verified.csv) · [Dev-20 benchmark](dev20/dev20_report.md)

## CPU jobs by launch phase

| Search | Jobs | Puzzles | Worker min | Attempts | Rebuilt | Accepted | Delayed recoveries | Job errors | Qualifying rows |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| screen deep | 10 | 10 | 8.4 | 10,995 | 4,774 | 1,035 | 239 | 0 | 0 |
| screen hybrid | 26 | 23 | 21.7 | 703 | 88 | 1,532 | 15 | 0 | 0 |
| screen neural | 13 | 13 | 10.9 | 32,880 | 4,302 | 1,757 | 117 | 0 | 0 |
| screen value | 17 | 15 | 14.2 | 4,526 | 656 | 3,074 | 9 | 0 | 0 |
| credit deep | 73 | 59 | 61.1 | 62,141 | 16,614 | 5,171 | 642 | 0 | 0 |
| credit hybrid | 50 | 40 | 41.8 | 1,210 | 137 | 2,831 | 6 | 0 | 0 |
| credit neural | 57 | 45 | 47.8 | 130,458 | 18,212 | 6,977 | 720 | 0 | 0 |
| credit value | 72 | 57 | 60.3 | 19,248 | 2,606 | 12,034 | 35 | 0 | 0 |
| evolution deep | 57 | 37 | 61.9 | 69,509 | 19,193 | 13,100 | 1,192 | 0 | 0 |
| evolution hybrid | 42 | 33 | 45.6 | 1,271 | 164 | 3,374 | 30 | 0 | 0 |
| evolution neural | 107 | 51 | 116.2 | 318,792 | 45,236 | 57,608 | 3,831 | 0 | 0 |
| evolution value | 53 | 40 | 57.5 | 18,164 | 2,672 | 12,113 | 60 | 0 | 0 |
| deep deep | 73 | 19 | 109.7 | 125,032 | 43,226 | 45,551 | 8,776 | 0 | 0 |
| deep hybrid | 22 | 13 | 33.1 | 851 | 90 | 2,215 | 30 | 0 | 0 |
| deep neural | 71 | 21 | 106.7 | 273,763 | 37,750 | 88,237 | 13,210 | 0 | 0 |
| deep value | 23 | 16 | 34.6 | 11,116 | 1,489 | 7,571 | 42 | 0 | 0 |
| exploit deep | 32 | 14 | 47.9 | 50,308 | 18,428 | 18,945 | 4,292 | 0 | 0 |
| exploit hybrid | 22 | 14 | 32.9 | 888 | 142 | 2,709 | 31 | 0 | 0 |
| exploit neural | 68 | 19 | 99.2 | 258,580 | 40,292 | 80,059 | 16,666 | 0 | 0 |
| exploit value | 13 | 11 | 19.4 | 6,230 | 1,313 | 4,306 | 23 | 0 | 0 |

## Reproducibility

Verified CSV SHA-256 `7e4b81978016a1e8e57c82660db35a972188b61c8d33b440d7506ea31946d984`. The logs in this directory retain the seed, wall time, counters and outcomes for each job. See [the review log](REVIEW.md) for intermediate comparisons and allocation changes. The session began at 2026-12-14T08:37:45+02:00. Search ends at 2026-12-14T11:17:45+02:00. The remaining 20 minutes are reserved for verification and reporting.
