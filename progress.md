# Santa 2026 progress

Written from files in `/Volumes/pics/kaggle/santa`. No search and no Kaggle submission were run for this note. Times below are as the source logs recorded them (Asia/Jerusalem unless a log used another zone).

## Latest score

| fact | value | source |
| --- | --- | --- |
| Live portfolio | `register_wall/work/best.csv` | `register_wall/strategy_log.md` |
| Instruction-length sum of that file | 124,437 across 1,000 rows | counted from the CSV for this note |
| File size / SHA-256 | 1,991,385 bytes; `eaec0cd281b117e9f7cbbb0e7d2b238d3dace7f0b87fb05d7ecfe73008637ef5` | file on disk; same hash as `register_wall/public/best_programs.csv` |
| Logged referee total | 124,437 | `register_wall/strategy_log.md` (11:00 and later entries) |
| Latest logged submission | 59959246, publicScore 124437, completed 09:00:30Z = 11:00 Asia/Jerusalem | `register_wall/strategy_log.md` |
| Submissions used | 2 of 50 | `register_wall/strategy_log.md` |
| Earlier logged submission | 59950213 scored 124,445 at 06:39 Asia/Jerusalem | `register_wall/strategy_log.md` |

`/Volumes/pics/kaggle/santa/work/best.csv` is not in this checkout. The live file named by the strategy log is `register_wall/work/best.csv`.

The Kaggle publicScore was not re-queried. This note only repeats the score recorded in the strategy log. The local instruction-length sum matches that logged total.

No markdown or log file in this checkout is newer than `register_wall/strategy_log.md` (mtime 2026-12-16 12:14 Asia/Jerusalem). The last strategy-log entry is the 12:05 opt_free_milp run, which left the portfolio at 124,437.

## What improved the score

Local search in the 16 Dec register-wall session did not shorten the portfolio.

The drop from 124,445 to 124,437 is recorded as a public-file merge, not a local engine win:

- The 06:22 local copy of `ozertuu/santa-2026-sota-portfolio-programs/best_programs.csv` refereed at 124,445 (SHA-256 prefix `784042748c4feb35`, 1,991,466 bytes).
- The later Kaggle copy refereed at 124,437 (SHA-256 `eaec0cd281b117e9`, 1,991,385 bytes).
- Seven rows shorter, none longer: `scored_0324` 157→156, `scored_0337` 107→106, `scored_0413` 140→139, `scored_0452` 191→190, `scored_0592` 183→182, `scored_0677` 213→211, `scored_0796` 205→204.
- Credits in the strategy log attribute those merges to Kavinda Mihiran (6 steps) and Sefa Çiçek hyperwalk lineage (2 steps), timestamped 07:07Z and 07:44Z.

Row-length comparison of `register_wall/baseline.csv` (sum 124,445) against current `register_wall/work/best.csv` (sum 124,437) matches those seven rows and those deltas.

The 11:50 strategy-log sentence that "the 8-step gain was a merge plus a cone rebuild" refers to that public-file history. The local cone rebuild that followed saved 0 (see below).

Earlier checkout files record a previous official score of 124,472 (`santa_dev20/STRATEGY_REPORT.md`, submission 59845842) and named CSVs `submission_124484.csv` through `submission_124472.csv`. Those are older than the 124,445 / 124,437 register-wall scores.

## Levers that saved 0

### Hub lattice

Source: `hub_lattice/report.md`. Run against `submission_124472.csv` (124,472). Fifteen longest puzzles. Steps saved against the bars: **0**. No puzzle improved. Every refereed candidate was longer than its portfolio row. Closest miss recorded: `scored_0405`, 689 versus a bar of 256.

Follow-on rounds in the same report, each recorded as score saved 0:

- Signed digits and wider bases (review 4:30)
- Product beam and shared-cofactor chain (review 5:00)
- Cofactor-difference bridge (review 5:30)
- Unaligned bit-windows and start-divisor grafts (review 6:00)

`hub_lattice/improved.csv` and `hub_lattice/submission_slice.csv` are header-only. The report ends by naming mixed-radix Horner as the next lever. No later log in this checkout records a mixed-radix Horner result.

### 64-vs-48 register control

Sources: `register_wall/report.md`, `register_wall/strategy_log.md`, `register_wall/work/cap48.log`, `register_wall/work/cap64.log`.

- Wall set: 310 puzzles with peak live registers ≥ 46.
- Cap 48 control and cap 64 relaxed run, same seed `20261216`, 32,000 trials, 5 workers.
- Puzzles shorter at 64 than both the baseline and the 48 control: **0**
- Step delta: **0**
- Cap 48 also saved **0**
- Both outputs total 124,445
- `cap48.log` and `cap64.log`: "Saved 0 instructions across 0 puzzles."

### Published engines

All of these ran on the 124,445 portfolio and recorded gain 0. Sources: `register_wall/strategy_log.md` and the matching sweep logs under `register_wall/work/`.

| engine | puzzles | improved | gain | total | log |
| --- | ---: | ---: | ---: | ---: | --- |
| `elf_multiplier_frontier` | 1000 | 0 | 0 | 124445 | `work/frontier_sweep.log` |
| `elf_tail_rollout` | 1000 | 0 | 0 | 124445 | `work/elf_tail_rollout_sweep.log` |
| `elf_whole_graph` | 1000 | 0 | 0 | 124445 | `work/elf_whole_graph_sweep.log` |
| `elf_shared_synthesis` | 1000 | 0 | 0 | 124445 | `work/elf_shared_synthesis_sweep.log` |
| `elf_target_blocks` | 1000 | 0 | 0 | 124445 | `work/elf_target_blocks_sweep.log` |
| `elf_congruence_generated` | 1000 | 0 | 0 | 124445 | `work/elf_congruence_generated_sweep.log` |
| `elf_block_rebuild` | 999 | 0 | 0 | 124445 | `work/elf_block_rebuild_sweep.log` |

A prior one-puzzle `elf_block_rebuild` on `scored_0183` finished in 6.4s: blocks=24 wins=0, referee 265→265, portfolio unchanged at 124,445 (`strategy_log.md`, `work/block_once_stdout.txt`).

### elfopt

Sources: `register_wall/strategy_log.md`, `register_wall/work/batch1.log`, `register_wall/work/history.csv`, `register_wall/work/focus_run.log`.

- 8s smoke on `scored_0183`: history total stayed 124445.
- Rounds h1, h2, and h3 on the 15 longest puzzles: each 124445 → 124445, 0 puzzles improved (`batch1.log`).
- Focus run on `scored_0183`: waves 1–5 each 124445 → 124445, 0 puzzles improved, length still 265 (`focus_run.log`, `history.csv`). Wave 6 was stopped mid-run and wrote no history line.
- Codex review and the 07:10 strategy-log tick: more elfopt on `scored_0183` saved 0.

`batch1.log` records `start elfopt_hall1` and does not record an end line. The five hall1 worker logs each show one puzzle unchanged (`scored_0183` 265→265, `scored_0069` 262→262, `scored_0218` 262→262, `scored_0051` 260→260, `scored_0744` 260→260) and empty `out_*.txt` files. A completed 15-puzzle hall1 total is not recorded in the strategy log.

### Cone rebuild

Source: `register_wall/strategy_log.md` only. No separate cone-rebuild result log is in `register_wall/work/`.

`work/cone_rebuild.py`: 1,000 puzzles, 145.9s, 8 workers, **0 hits**. Portfolio stayed 124,437. `scored_0155` still has a branch of 6 and `scored_0183` a branch of 7; the log says neither shape cut them.

The same 11:50 entry also records a public merge recheck: the ozertuu file was still SHA-256 `eaec0cd281b117e9`, referee 124,437, and later public datasets yielded **0** shorter valid rows.

### opt_free_milp

Source: `register_wall/strategy_log.md` only. No separate MILP result log is in `register_wall/work/`.

- Probe on `scored_0865`: four clusters, HiGHS optima 18, 18, 18, and 16, equal to the incumbent cones.
- Full run: 690 puzzles, 15.8s, 6 workers, **0 hits**. Portfolio stayed 124,437.

### Free-divisor constructor

Two recorded runs, both with 0 kept wins against the portfolio rows they were compared to:

1. Dev-20 standalone constructor, `santa_dev20/free_divisor_results/report.md`: 20/20 verified, 7,282 instructions versus reference 4,549 (Δ +2,733). Outright wins: **0 of 20**.
2. Register-wall Cohort-10, `register_wall/strategy_log.md` and `register_wall/work/standalone_cohort10.json`: 10/10 finished at 2,531 ops versus 1,971 on the same rows in the then-current `work/best.csv` (+560). bits/op 5.8835. **0 outright wins**. Rechecked for this note: the ten JSON programs sum to 2,531; the same ids in `register_wall/baseline.csv` sum to 1,971.

`register_wall/report.md` lists free-divisor Cohort-10 as closed earlier and not rerun in the 64-vs-48 measurement.

### Other zero results the logs record

- Earlier register-cap search: `register_wall/runs/m64/search.log` shows 1 step saved at 200 puzzles, then `optimize.py` raised `ValueError: illegal operation at step 2` and exited 1. `work/codex_strategy_prompt.md` records that `search.cpp` claimed one saved step and the program failed the referee. Strategy log: one illegal program and no kept step. `runs/m48/` has no search log.
- Codex review H2: private-cone engine `register_wall/engine/per_puzzle.cpp` as written cannot install a shorter chain (`splice` keeps the old target node). The review calls that a zero-step ceiling. The prompt written before the review said the file had not been run.
- Codex review H3: a 64-register probe cut schedule failures from 298 to 12 and produced zero shorter programs. The only recompute in the portfolio is one step on `scored_0450`.
- 14 Dec overnight elfsearch: 60 puzzles × 15 minutes, **0 improvements**, merged candidate 124,472 (`elfsearch/reports/overnight_3h.md`).
- 14 Dec session3h v23: saved **0** instructions against submission 59845842; portfolio stayed 124,472 (`elfsearch/session3h/REPORT.md`).
- `santa_dev20/STRATEGY_REPORT.md`: independent local search saved zero; credited public rows produced the drop to 124,472.

## Could not verify

- Live Kaggle publicScore for submission 59959246: only the strategy-log record was used.
- Cone rebuild 0 hits and opt_free_milp 0 hits: only `register_wall/strategy_log.md` records those counts; no dedicated run log was found.
- Radix pilots: `register_wall/report.md` says they were closed earlier and not rerun, but no dedicated radix-pilot log with a saved-step count was found.
- Mixed-radix Horner after the hub-lattice 6:00 review: named as the next lever; no result log found.
- Full elfopt hall1 round: start is logged; a finished 15-puzzle total is not.
- `runs/m48/`: directory is empty, so a 48-register counterpart to the failed m64 search log is missing.
- Whether any work happened after 2026-12-16 12:14 Asia/Jerusalem: no newer markdown or log was found in this checkout.

## Git

This directory is not a git repository. Commit and push were not attempted for this note.
