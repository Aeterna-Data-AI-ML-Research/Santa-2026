# Santa 2026: what our engine work did, 22–24 December

Score is the total number of instructions across 1,000 puzzles; lower is better. All numbers come from the referee (`tools/verify.py`) and from Kaggle's scoring of submissions made through the main notebook (`santa-2026-o-engine-log`).

## Score

| When (IST) | Kaggle score | What changed |
|---|---|---|
| before 22 Dec | 124,472 | first portfolio |
| 23 Dec 03:10 | 123,894 | public merges plus the first own gains |
| 23 Dec 12:10 | 123,877 | Kaggle round 2 and the Mac hunter |
| 23 Dec 18:17 | 123,860 | round 3 (8 own instructions) plus a public merge |
| 23 Dec 23:40 | 123,846 | round 4 and the long-chain weight (K5) |
| 24 Dec 05:58 | **123,825** | round 5 plus hourly public merges |

On 24 Dec at 05:11 the top-5% line was **123,797** (7,302 teams), so we finished the session 28 short of it. Overnight the line fell 19 while we gained 21, so we are only just keeping pace.

## The engine

`vsa.cpp` (notebook), `vsr.cpp` and `vsv.cpp` (search) are one value-set annealer. For each puzzle it keeps the set of values the program computes. It repeatedly picks a target value, drops the target's private chain (the values only it uses) and rebuilds the chain from other values, including near-miss products A×B ± R. A register scheduler (`sched.cpp`) then turns the value set back into a program that fits in 48 registers.

## What worked

Each line names the setting and the evidence. Bench tests use `bed3.py`, which heats a near-record program, cools it again and reports the distance from the record in % (negative is better). The ± is one standard error.

1. **Rebuilding long private chains with near-miss products** (22 Dec). Puzzles with 3.9+ instructions per target hold nearly all the known gaps, and the first engine was weak there. Rough starts went from 13.7% to about 11.5–12% above the record.
2. **Growth rule** (`VSA_UP` .3, `VSA_PW` 2). A rebuild may be one instruction longer, with a chance that fades to 0 at 80% of the run. Without it runs froze.
3. **Remainder search** (`VSA_MS=50`). It finds known 3-step private chains 83% of the time (was 51%) and 4-step chains 68% (was 14%). Runs end 1.1–1.6 points better (3.5 and 2.6 SE). All four round-2 gains had it on; none came in 4.1 h with it off.
4. **10 cycles per run** (`VSA_CY=10`). Across rounds 2 and 3, 10-cycle runs gave 7 gains in 64 CPU-h, other settings 2 in 44 h.
5. **Starts from unrelated programs near the record** (`lineage.py`, `starts.py`). Every early gain came from a start that was not the record itself.
6. **Starts 0–1 above the record, 15% from the record itself** (arm B, `kaggle/search_body_v7.py`). Rounds 1–3 had 5 of 10 gains from these starts in 22% of the time. In round 4's A/B test, arm B found 1 gain per 20 CPU-h and the control 1 per 66 h. Round 5 used arm B everywhere and found 5 gains, against 2 in round 4.
7. **Pick chains of 5+ steps twice as often on puzzles of 118+ instructions** (`VSA_K5`, default `best>=118 ? 2 : 1`). Long puzzle sets gave −0.74 ± 0.32, −0.68 ± 0.23 and −0.54 ± 0.36. On 97–115 puzzles it was worse (+0.54 ± 0.31), so it only applies to long puzzles.
8. **More time on 125+ instruction puzzles.** In round 3, puzzles of 95–124 instructions gave 0 gains in 34 h, 125–149 gave 3 in 33 h, and 150+ gave 2 in 6 h. Round 4 gave 125–149 1 gain in 41 h and 150+ 1 in 36 h. Job weights moved toward long puzzles (`mkjobs.py`, `kaggle/build_k.py`).
9. **Only puzzles with a known shorter length.** All Mac gains came from puzzles where a shorter program is known to exist.
10. **Hourly merge of newer public programs** (`pubhour.sh`). It added about 15 instructions overnight. The notebook records each merge separately from our own gains.

## What did not work

| Idea | Result |
|---|---|
| Heated ("melted") restarts | 0 gains in 23 CPU-h; dropped in round 4 |
| Crossover from the program pool | worse than plain restarts |
| Equal-length plan memory (`vsz.cpp`) | about 1 gain per 2,000 tries |
| Adaptive rebuild choice (`vsb.cpp`, `VSA_AD`) | +0.27 (worse) |
| Fewer long-chain picks (K5 = .3 / 0) | +0.81 ± 0.32 / +1.71 ± 0.58 |
| K5 = 3 or 4 instead of 2 | −0.26 ± 0.46, −0.49 ± 0.36 vs 1; not better than 2 |
| K5 threshold 4 or 6 steps instead of 5 | +0.11, +0.57 |
| K5 = .5 on 97–117 puzzles | −0.32 ± 0.23 and +0.10 ± 0.26: no clear effect |
| Weighted target choice (`VSA_TW`, 0.05–0.5) | one set −1.81 ± 0.77, three others between −0.40 and +0.51: luck |
| `VSA_MS=100` | no better than 50 |
| `VSA_NM` 300, 400, 1200 | +0.07, −0.17, +0.50 |
| `VSA_MR` 4, 24 | +0.06, +0.20 |
| `VSA_TS=0` | +0.37 ± 0.25 |
| `VSA_BIG=70` | −0.47, +0.02, −0.07 on three sets |
| Rebuild share .9 | worse than .8 |
| Cooling schedule variants (UP .3/1, PW 1/4, HI .6/3) | none better by more than 1.3 SE |
| Kaggle TPU | the job never left the queue |
| Python engine (before 22 Dec) and the register-wall searches | 0 gains |

## Production numbers

| Round | Time (IST) | Kaggle runs | CPU-h | Own gains on Kaggle |
|---|---|---|---|---|
| 1 | 22–23 Dec night | 68 | 43 | 2 |
| 2 | 23 Dec morning | 183 | 43.5 | 4 |
| 3 | 23 Dec 12:18–17:50 | 369 | 88 | 5 (8 instructions) |
| 4 | 23 Dec 18:23–23:58 | 242 | 86 | 2 |
| 5 | 24 Dec 00:00–05:25 | 259 | about 85 | 5 |

The Mac hunter (`hunt.py`, low priority, pauses when the user's own jobs need the cores) found several more, including 0628 196 → 194, 0528 122 → 120, 0332, 0609 and 0079.

## Lessons about running it

- Pushing a new version of a running Kaggle notebook does not stop the old one. The old version keeps one of the 5 CPU sessions and its log becomes unreadable. Only the website can cancel it.
- Kaggle's submission day resets at 02:00 IST.
- `hunt.py` used to stop managing its runs 10 minutes after its end time and could leave paused runs frozen. It now keeps managing until every run ends.
- Inline `#` comments in the generated search body once commented out the rest of a line. Keep comments on their own lines.
- A notebook that attaches public datasets can silently take public programs. The builder now uses only the saved portfolio, so own and public gains stay separate.

## Next ideas

- Round 6 (same setup as round 5) was started on Kaggle at 05:32 on 24 Dec and runs until about 11:30. Collect its logs with `livelog.sh` and merge any gains with `gain.sh`.
- Gains per CPU-hour are the limit: about 1 per 17 h on Kaggle. Rounds should stay on arm B starts and 125+ puzzles. More ideas should be judged on `bed3.py` with three or more puzzle sets before they reach production.

## 31 Dec: five improvements, executed one after another

Each item states what was tried, the number that decided it, and SUCCESS or FAIL.

### 1. Which records get the run time: FAIL (no new predictor), one side finding applied

Goal: find a sign, visible before a run, that a record can still be improved, and give those records the run time.

Data: 1,649 plain record-start runs (Kaggle rounds and home bench), grouped by puzzle and record length.

| Candidate sign | Result | Verdict |
|---|---|---|
| Share of earlier runs that ended exactly level | all level 3 wins in 111 runs (2.7 %), rest 9 in 547 (1.6 %), one-sided p = 0.33 | not significant |
| Mean end height of earlier runs | no trend (0.7 % to 2.8 % with no order) | no |
| Equal-cost base moves kept in 60 s (new tool `bmrun.py tb=0.01`) | later improved programs median 30, worn records median 32.5 (18 each) | no |
| Number of earlier runs at that length | runs 1-2: 3.4 %, runs 3-5: 2.9 %, runs 6-9: 1.9 % | already used by the round planner |

Nothing beats the rule already in use (fresh and little-tried records first).

Side finding, applied: the round planner kept every puzzle of the bench queue out of the Kaggle pool. The queue holds about 1,000 lines (30 hours of bench work), so Kaggle was left with 40 records, 33 of them worn. Now only the first 200 bench lines reserve their puzzle (scratchpad file `roundbusy`). The pool grows to 156 records and the 64 that a round runs hold 15 worn ones. By the measured rates that is about 3.6 % per run in place of 2.0 %. First round with it: 39 (result in item 3).

Tools: `scratchpad_tools/softness.py`, `alloc1.py`, `softset.py`.

### 2. More starts from another lineage: FAIL (supply is exhausted)

Goal: more starts of the one kind that wins often. Equal-length programs of another lineage that share under 60 % of their values with our record won 10 of 41 runs (24 %).

| Source of new starts | Result | Verdict |
|---|---|---|
| Public banks and pools, rescanned 31 Dec 18:08 (44,081 program rows, `bankscan.py`) | equal-length far starts at 120+ steps exist on 4 puzzles, all used already; 0 new | empty |
| Running a used start again (bench arm eq1 a1) | 0 wins in 32 runs | a start wears out after its first runs |
| Our own far states at record length, made by the base kick (bench kbe) | 0 wins in 14 runs | no |
| Descent of longer public programs to record length (bench dz eq) | 0 wins in 6 runs; 11 of 77 descent runs went down one step, 2 puzzles reached record length | no win yet |
| Our own walks back to record length (own0) | near relatives only (median 88 % shared) | no |

Reading: a far start wins because another engine built it and ours looks at it with a fresh eye. A far state that our own engine produced has already been relaxed by that engine, so nothing is left in it. New supply can only come from outside: the 12-hourly check of the public repository and the public-file watch keep running, and records they make shorter get follow-up runs at once (3 wins in 20 such runs today).

Left running: descent on one Kaggle notebook per round and 400 bench lines; they cost nothing extra and are the only open own source.

### 3. The Kaggle round pool: APPLIED 31 Dec 18:15, outcome open until round 39 ends (about 02:15 on 1 Jan)

Goal: stop spending Kaggle rounds on worn records. Round 37 ran 127 standard runs on the old pool: 0 wins (58 level, 40 at +1, 29 higher).

Cause found in item 1: the planner excluded every puzzle that had a line anywhere in the bench queue, which left 40 records, 33 of them with 6 or more runs at their current length.

Change: only the first 200 bench lines (what the bench reaches during one round) reserve their puzzle. Planner dry run for the same moment:

| | Records in the pool | Of the records a round runs: worn (6+ runs) | Little-tried (under 6 runs) |
|---|---|---|---|
| Before | 40 | 33 of 40 | 7 |
| After | 156 | 15 of 64 | 49 |

Expected effect by today's own table (runs 1-5 at a length win about 3 % per run, runs 6-9 about 1.9 %): roughly one and a half times the wins per round on the standard notebooks. Round layout from round 39: notebooks 1-2 standard on the new pool, notebook 3 base kick, notebook 4 descent.

Round 38, the last round on the old pool (ended 20:35): standard notebooks 0 wins in 50 runs (7 level, 22 at +1, 21 higher); kick notebook 0 wins in 24; descent notebook 6 steps down in 32 runs, one of them a real record (0150, 150 to 149).

Round 39 was built on the new pool at 20:39 and all four notebooks were pushed: 64 records, none worn (28 with a first-run rate of about 8 %, 14 at about 3.3 %, 22 at about 3.1 %; tries at the current length 0 to 5). Notebooks 1-3 run them twice (128 runs), notebook 4 runs descent (32 runs).

Outcome, round 39 (ended 01:40 on 1 Jan): SUCCESS so far, on small numbers. Standard notebooks on the new pool: 2 records in 96 runs (0150 149 to 148, 0012 158 to 157; 35 level, 28 at +1, 31 higher). The old pool gave 0 records in 177 standard runs over rounds 37 and 38. Two against none is a one-in-eight chance result, so rounds 40 and 41 (same pool rule) have to confirm it. Descent notebook: 0 steps down in 32 runs this round. Score after the round: 123,164.

### 4. Bench capacity: SUCCESS (back to full; measured, not fixed by us)

Goal: get the home bench back to its 17 slots. On the morning of 31 Dec the second Mac ran at about 6 % of its usual speed and its runs were thrown away by the weak-run guard.

Measured with `scratchpad_tools/benchcap.py` at 18:10:

| Machine | Slots | Runs in the last 2 hours | Flagged slow | Full-speed CPU-hours per hour |
|---|---|---|---|---|
| Second Mac | 10 | 41 | 0 | 9.7 |
| Windows machine | 6 | 22 | 0 | 5.8 |
| This Mac | 1 | 4 | 0 | 1.1 |

The second Mac's slow runs stop at 13:00 (10 flagged between 12:00 and 13:59, none in 79 runs since 15:00). The heavy load on that machine ended by itself. The bench now delivers about 16.6 CPU-hours per hour against about 7 in the morning.

What stays in place: the weak-run guard (a run at under a quarter of the machine's usual speed is discarded and its line goes back in the queue), so a slow spell costs time and no false results.

### 5. The kick variants: FAIL for the kick itself; one new lead (seed insertion) under test

Goal: make the base kick (ban a few shared values for the run, then cool) win more often than a plain run.

| Variant | Test | Result | Verdict |
|---|---|---|---|
| Cool restart (0.40) after the kick | 300 s local, six records, 0 / 2 / 4 / 8 banned values | plain cool run: 4 of 6 level; 2 banned: 1 of 6 level; 4: 2 of 6; 8: 0 of 6; no win in 18 kick runs | FAIL |
| Kick at full run length on Kaggle | round 38, notebook 3, 3 banned values, 24 runs | 0 wins, 5 level, 16 ended 2 or more above | FAIL |
| Kick on the home bench | 600 s and 1,500 s runs | 0 wins in 41 runs | FAIL |
| Aim the ban by value features | 13 exact wins: values the win removed against the other shared values | same targets served, size and depth (mean rank 41-45 %) | cannot be aimed |

All kick wins remain the two on puzzle 0346 (156 to 155 to 153). The kick notebook is switched off from round 39 (scratchpad `roundkick` moved to `roundkick.off`); the engine code `vkb.cpp` stays.

New lead found on the way, SEED INSERTION (`scratchpad_tools/seedtest.py`, `seedrank.py`, `seedtime.py`, `seedscan.py`):

| Question | Test | Result |
|---|---|---|
| Is a win "one new value, then a short cold search"? | pin one of the win's own new values on the start program, cold anneal 0.35 to 0.25 for 20 s | shorter program in 11 of 247 cases (5 of 13 wins); random new values: 0 of 52. Greedy polish in place of the anneal: 0 of 247 |
| How reliable is a winning seed? | the 11 winning seeds again, three random seeds each | 3 s: 5 of 33, 6 s: 7 of 33, 12 s: 10 of 33, 20 s: 12 of 33. Two seeds win every time, most win now and then |
| Can the right seed be ranked in advance? | score = program values that can be rebuilt in one step from the seed | 19,000-35,000 candidates per program; about 750 have a score of 1 or more and hold 5 of the 11 winning seeds; 6 winning seeds score 0 |

Reading: the mechanism is real, the ranking is weak. Real test started 19:42: scan every candidate with a score of 1 or more (4 s each) on one start known to be improvable and on four worn records. Result below when it is in.

Seed scan, first real test (31 Dec 19:42 to 21:04; every candidate with a score of 1 or more, 4 s each, about 0.85 CPU-hours per program):

| Program | Seeds scanned | Wins | Seeds absorbed at no cost |
|---|---|---|---|
| 0632, a start known to be improvable | 789 | 2 (two seeds that the earlier test did not have) | 204 (26 %) |
| 0900, worn record | 679 | 0 | 65 (10 %) |
| 0483, worn record | 766 | 0 | 48 (6 %) |
| 0239, worn record | 660 | 0 | 46 (7 %) |
| 0551, worn record | 756 | 0 | 41 (5 %) |

Verdict so far: PARTLY. On the improvable start the scan costs about 0.45 CPU-hours per win, against about 2.7 for plain runs on such starts (one program only). On worn records: 0 wins in 2,861 seeds. It does not open worn records. Two follow-ups started 21:06: the scan on the ten most recently improved live records, and the share of absorbed seeds (26 % against 5-10 % above) as a sign of an improvable program.

Seed scan, follow-ups (31 Dec 21:06 to 22:23): FAIL on our own records.

| Test | Result |
|---|---|
| Scan (score 2 or more, 4 s per seed) on the ten most recently improved live records | 0 wins in 1,925 seeds (2.1 CPU-hours); 1-8 % of seeds absorbed at no cost |
| Share of absorbed seeds as a sign of an improvable program (60 sampled seeds each) | 12 programs that were later improved: median 7.5 of 60; 12 worn records: median 4 of 60; the two groups overlap almost fully |

Final verdict on seed insertion: the mechanism is real, and on an unworn start from another lineage the scan found 2 wins in 0.9 CPU-hours. On our own records, fresh or worn, it found 0 wins in 4,786 seeds (5.3 CPU-hours), and the absorbed share does not rank records. Not rolled out to the other machines. Kept as a tool (`scratchpad_tools/seedscan.py`) for the day a new equal-length program of another lineage appears: one scan costs under one CPU-hour.

### Summary of the five items

| # | Item | Verdict |
|---|---|---|
| 1 | Which records get the run time | FAIL: no new predictor |
| 2 | More starts from another lineage | FAIL: supply exhausted |
| 3 | Kaggle round pool | SUCCESS so far: 2 records in 96 runs in round 39, against 0 in 177 on the old pool |
| 4 | Bench capacity | SUCCESS: 17 of 17 slots at full speed |
| 5 | Kick variants | FAIL: kick closed; seed insertion real but no gain on our own records |

Score during the run: 123,173 to 123,167 (0150 from the descent notebook, the rest from follow-ups on records that public files had just made shorter).

## 1 Jan: win rate by puzzle class and run history

Item 1 (above) looked for a predictor of soft records and found none, but never split the history by puzzle class.
Split that way, 1,769 plain record-start runs on records of 120+ steps give:

| record kind | live records | wins / runs | per run |
|---|---|---|---|
| eq39, puzzle won a plain run at an earlier record | 13 | 9 / 118 | 7.6 % |
| mix40, won before | 9 | 5 / 97 | 5.2 % |
| mix30 / mix40 never won, runs 1-2 at the current length | 24 | 20 / 448 | 4.5 % |
| eq39 never won (flat over run number) | 64 | 17 / 451 | 3.8 % |
| mix30 / mix40 never won, runs 3+ | 134 | 4 / 447 | 0.9 % |
| mix30 won before | 10 | 0 / 71 | 0 |
| mix50, eq49, eq59, under 120 steps | 746 | 0 / 400+ | 0 |

Rounds 39 and 40 ran mostly the 0.9 % row (3 records in 192 runs).

Applied: `prio.py` writes a rate per record; `mkround.py` ranks the Kaggle pool by it from round 42 (dry run: 49 of the
64 records are eq39, expected 4.1 wins per 100 runs); `qorder.py` ranks the bench queue by the same rates with descent
lines as every fourth; bench batch p1 (22 won-before puzzles x 6 runs, 24 fresh mix records x 2).

First reading of the two "won before" rows (10:35): bench 0 wins in 35 runs (2,200 s), local 1 win in 22 runs (900 s,
0685 161 -> 160) = 1 of 57 = 1.8 %. The 7.6 % and 5.2 % rest on 118 and 97 runs and look like an overestimate; the rows
to rely on are the class rates with 450 runs each (eq39 3.8 %, mix first two runs 4.5 %). Verdict on the ranking: OPEN
until round 42 and the rest of batch p1 are read.

## 1 Jan: the public file moved from 123,518 to 123,268 (and our public check was blind for 13 hours)

At 10:24 UTC the author of the repository PGKM16/2026santakaggle published the Kaggle notebook "Cool Santa": their own
programs merged with the public best, 123,268 steps. Within half an hour at least ten other public notebooks carried the
same table, and 353 teams dropped to 123,268 or below within an hour.

| Part of the 250 steps | Puzzles | Steps |
|---|---|---|
| identical to a program in the repository (merged by us on 30 Dec) | 88 | 236 |
| new | 6 | 14 |

Merged as public gains: 0208 201 -> 200, 0292 46 -> 45, 0397 166 -> 165, 0412 162 -> 160 (5 steps).

Bug: `poll.py` matched dates with `2026-`, so from 00:00 UTC on 1 Jan it skipped every file updated in 2027 and every pass
reported "no shorter public program". Fixed (any year); the first repaired pass fetched 44 updates. No other live script
had the same pattern (`cover.py`, a manual tool, was fixed as well).

Medal lines (`linefc.py`): teams that have merged kept 59 % of the lead they had over the old public file. If every team
within 300 steps of it merges, silver settles near 123,100 and bronze near 123,200.

Queued: 12 standard reheats on the merged records (bench f2) and 8 on two new equal-length programs of another lineage (eq1).

## 1 Jan, afternoon: all public notebooks run in 2027, read one by one

All 37 public notebooks with a run in 2027 were read, and every program they carry was refereed: nothing public is shorter than our record on any puzzle.
Most are merges or replays of public files; the others are analyses, constructors far behind the front (174k and more), and a few small searches of their own.

Already in use here: merging every public file, slow cooling, reheats from the record, starts from another lineage, fresh records searched again at once, lineage banks.

Added today:

| What | Before | Now | State |
|---|---|---|---|
| Puzzles where a published length table proves a shorter program | 17 | 65 (91 steps) | batch `gap2`: 19 puzzles x 6 standard reheats. Earlier runs on such puzzles won 3 of 70, no better than their class |
| Equal-length programs of another lineage found in public work logs | - | 5 programs on 3 puzzles (0407, 0426, 0739) | batch `ex1`, 20 runs; 16,397 programs read, none shorter than ours |
| Growth from nothing (targets join four at a time, then one last cooling) | not built | engine `gr1` (`scratchpad_tools/gr_tail.cpp`) | batch `gr1`: growth against one cooling in the same 2,200 s, 24 puzzles |

Growth is the method of the PGKM16 repository (github.com/PGKM16/2026santakaggle, `grow/grow.py`), behind its notebook "Cool Santa"; the driver here is our own code around
our own engine. What its author measured: on mixed 12-digit puzzles 4 instructions in about 48 core hours, on independent ones 11 in 28; later batches 0 in 14.3 and 3 in 8.2
core hours; polishing pays only from ends within one step of the record (5 of 8, against 0 of about 35). Those were records of 26 Dec, longer than ours today.
Rule fixed before our run: polish only if at least 3 of 24 grown ends are within +1 of the record, otherwise the method is closed. A shorter mean than the control alone is not a gain.

Read and not built: parallel tempering (two one-step gains, no control, settings not published), recombination of several programs by exact solvers (0 on 1,000 puzzles by another
team, negative here too), deep rebuild on a GPU (5 wins in 68 runs of 15 islands x 1,800 s, far below a reheat per CPU hour; closed on CPU here), ranking filters, MAP-Elites, learned priors.

## 1 Jan, 16:30: two more public repositories in the 12-hour check

github.com/ppx16/santa2026-engines and github.com/codzze/santa-2026-elf-calculator are now read next to PGKM16/2026santakaggle (`ghmore.py`, `ghwatch2.sh`; data files only,
nothing from them is run). First reading: 42,558 programs, 8,196 valid ones at our length, none shorter. Their best tables stand at 123,248 and 123,591 against our 123,138.
Control: against our own table of 30 Dec the same check does find shorter programs (`--base=FILE`). Yield: 7 equal-length programs of another lineage
(0037, 0038, 0157, 0290, 0508, 0653, 0860) -> bench batch `gh1`, 4 runs each.

## 1 Jan, 20:15: the external drive dropped out at 18:09

All five local searches stopped with a bus error in the same second, and the Python worker went with them. Processes that survived kept a revoked
working folder: the submit loop, the Kaggle round chain and the fresh-record watcher ran on without doing anything, and the job server's leaderboard
thread ended, so the dashboard showed the 18:02 medal lines until 20:23. Lost: about 2 h of 5 local slots, one submission slot (123,135, ready 18:33). No data file was damaged
(the solution file refereed valid). The two other machines were not affected.

Fixes: `lwkeep.sh` restarts every helper that died or whose working folder is gone; the job server's log call survives a failed write; `daychain8.sh` can be restarted
between rounds.

Bug in the growth test `gr1`: the engine reports the steps of its last stage only, so the job server took each full run for a weak one and repeated it up to three times.
Fixed (rule off for `eng=gr1`). First runs so far: 9 of 24 puzzles, best +3 above the record, none within +1; the rule needs 3 of 24 (`grread.py`).

Who moved on 1 Jan (`moved.py`, 12:00 to 20:23): 1,208 teams improved, 538 of them landed on a copy of the public table (123,244-123,269), 82 passed us.

20:31, second effect of the drive: a stall of a minute or two made the workers time out and ask again, so 20 queue lines were handed out without ever running. The job server
now puts a line back when its machine has not reported the job for 15 minutes.

21:00, growth test `gr1` stopped early: 11 of 24 puzzles done, none within +1 of the record (best +3), and worse than one plain cooling on average (+9.8 against +8.3 on 10 pairs).
Three of the remaining 13 would all have had to do what none of 11 did. CLOSED for our engine. Batch `gap2` (records where a published length proves a shorter program): 0 wins in
35 runs, moved behind the records with a better measured rate.

Pace (`pace.py`): teams below 123,135: 285 at 12:00, 350 at 16:00, 361 at 18:00, 371 at 20:53. We leave the silver ranks when 50 more pass.

## 1 Jan, 21:20 to 23:40: looking for a better search method

Question: which change to the search itself gives shorter programs at equal running time? Two yardsticks, always paired with the unchanged engine: 21 unrelated poor starting programs for 30 s ("from nothing", a pair scatters by about 4.5 steps), and 40 of our own programs of 27 December, all shortened since, reheated for 40-60 s ("reheat", about 1 step).

| Idea | From nothing | Reheat | Verdict |
|---|---|---|---|
| Numbers may stay unbuilt for a while, at a price | +1.1 to +2.1 ± 0.9 | | closed |
| Prefer rebuilds not used before | +0.6 and +0.2 ± 0.8 | | closed |
| Remember rebuild plans and repeat them cheaply | +0.2 to +1.2 ± 0.7 | | closed |
| Random, changing price per number | | +0.05 ± 0.17 | closed |
| Swap a shared number, repair its dependants from remembered plans | -2.2 ± 0.7 (fresh seeds) | +0.8 ± 0.2 | heats the walk |
| The same, only swaps that do not lengthen the program | running | -0.25 to -0.35 ± 0.14 | promising |
| The same at low temperature | | -0.07 ± 0.12 | no gain |

The swap (`methods/me.py`, engine `methods/me2.cpp`, options `VSA_PM=25 VSA_ME=4`) is the cheap move for shared numbers that the engine lacked: thousands of them per 20 s. Now on the home machines: old and new engine on the same records for the full 2,200 s (`bench=mr`), and 600 s runs from the 27 December programs (`bench=ms3`).

### 2 Jan, 01:35: where in a run the wins happen, and shorter runs

- The gain of the shared-number swap on our real programs did not repeat: -0.25 to -0.35 ± 0.14 in the first test, +0.07 to +0.38 ± 0.14 in the second. From nothing it held three times (-1.2 to -2.2). It speeds up the disordered part of a cooling only. Not rolled out.
- `methods/wintime3.py`: all time-stamped Kaggle reheats, 2,019 runs, 62 separate wins. First shorter program by tenth of the run: 18, 9, 4, 10, 5, 2, 4, 6, 3, 1. So 41 of 62 (66 %) come in the first 40 % of the run (temperature 0.68 to 0.44); repeat runs on a record 15 of 23. Wins per hour would be 1.65 times as high (about 1.35 to 1.95) if runs stopped there.
- Rolled out: `VSA_STRETCH=2.5` in `vslow.cpp` and `methods/el3.cpp` (the run ends at 40 % of the same cooling), 880 s instead of 2,200 s, on the home machines from 01:35 and in Kaggle rounds from 45 (20 runs per core instead of 8). With the option off both engines give the old results exactly.

### 2 Jan, 04:00: checks of the finding, and how far the engine moves

- Without the descent notebook (longer programs of other teams as starts): 30 of 46 wins on true records in the first 40 % of the run (65 %), 15 of 21 on repeat runs; descents 12 of 17. Descents now run short as well.
- Distance test (`methods/dread.py`, home machines, `el4.cpp` prints how many helper numbers of the start were replaced and the mean length), 14-19 puzzles per setting against the standard: rebuild share .5: -0.5 ± 0.2 steps and -2.7 ± 1.8 % replaced; share .25: -0.7 ± 0.3 and -4.6 ± 2.2; four times the growth: +3.1 ± 0.6 and +15 ± 5; fewer near-miss repairs: 0.0 and +0.9 ± 2.9; swaps: -0.1 and -0.3 ± 1.9. All settings lie on one line, about 5 % more numbers replaced per extra step of length. So these settings only act like temperature, and no faster way of moving was found.
- The swap ended 0.7 ± 0.4 steps worse on live records (10 puzzles) and was taken out.

### 2 Jan, 05:34 to 07:05: working folder lost and rebuilt; a stronger test set

- The working folder outside the project was deleted. All 1,000 programs, the win records and the code were recovered (123,126); run logs before 2 Jan 05:34 are gone. Working data now lives in `work/` with its own private history.
- New test set (`methods/oldsets.py`): 681 of our own earlier, longer programs of 354 puzzles, read from old notebook copies. Every start is known to be improvable, so win rates are far higher than on records.
- Running (`methods/mkold.py`, batch ms6, 72 starts): equal CPU per start, 1 x 880 s (.68 to .44), 2 x 440 s (.68 to .56), 4 x 220 s (.68 to .62), and 880 s from .60 to .42. Reader: `methods/ms6read.py`.

### 2 Jan, 08:05: short runs are not confirmed yet

- Since the roll-out, 331 short runs on true records (196 at home, 135 in Kaggle round 45) gave no win; the old logs had suggested about 1.1 to 1.7 % per run. Round 44 (long runs) also gave 0 of 128, so the records may simply be worn.
- Batch ms6 now measures it directly: full 2200 s runs against short 880 s runs and 220 s runs, from the same improvable starts.

### 2 Jan, 10:05: better programs are far away, our reheats stay near

- Batch ms6 stopped after 14 starts: 4 of 113 runs shortened a start that is known to be 2-5 steps too long (full 1 of 11, short 2 of 25, 220 s 1 of 53): undecided, and too rare to decide in a day.
- `methods/gapdist.py`, 480 recorded improvements in the classes our engine wins in (eq39, mix30, mix40, 120+ steps): the better program replaces a median of 69 % of the old helper numbers, under 30 % in only 14-24 % of cases. A reheat replaces about 27 %. In the other classes (wide targets) the median is 20 %.
- Running: batch ms7, 20 puzzles, runs from scratch (hi 2.6, 4,400 s) with and without the swap of shared numbers, which gained about 2 steps in 30 s runs from scratch.

### 2 Jan, 10:21: Kaggle rounds restarted; start temperatures between restart and from scratch

- Round 46 (10:21 to about 15:25): notebooks 1 and 2 = short restarts on the 128-record pool; notebooks 3 and 4 = 16 records from scratch without / with the swap of shared numbers (engine `el4.cpp`, pairs, read with `methods/ms7kag.py 46`). Rounds 47 to 50 follow every five hours (`scratchpad_tools/daychain9.sh`, plans from `round_pre.sh`).
- The file that widens the pool (`roundbusy`) had been lost with the old folder; without it a round had only 49 records and half its time would have been idle.
- Home bench: ms7 cut to 10 puzzles; new batch ms8 starts the same puzzles at .9 and 1.6 (4,400 s, growth as in a standard run at that temperature). Earlier evidence there is thin: 8 runs at .9 (1 win); 72 runs at 1.0 to 2.2 without a win were on wide, stiff targets.

### 2 Jan, 11:10: the rebuilt queue had worn the same puzzles

- 260 short record runs since the rebuild, 0 wins. Cause found: with the try history lost, the ranking put eq39 first, so 243 of the 261 runs went to 37 puzzles of that class, five to eight runs each. This is not a fair verdict on short runs.
- New queue (`methods/mks2.py`, batch s2): all 250 records of the winning classes, least tried first, each with one full run and two short runs, so run length is compared on real records while hunting. Reader `methods/s2read.py`.
- `prio.py` takes earlier wins from the saved win files again; eq39 rates lowered to 2.5 to 3 %.

### 2 Jan, 12:05: from scratch ends too long; a restart at .9 is far and close at once (one run)

- From scratch (4,400 s): five pairs, without the swap +4 +5 +6 +8 +13 above the record, with it +3 +3 +5 +10 +11. Swap against none about -0.8 (not significant). Too far from the record to hunt with.
- First run started at .9 (puzzle 0139): 73 % of the helper numbers replaced, end +1. That is the distance of a typical improvement at almost record length. One run only.
- Home test moved to starts at .9 and 1.1 on 20 records; Kaggle round 47 compares .68 and .9 on the same 32 records (`mkround_hot.py`, file `roundpair`).

### 2 Jan, 12:40: compiler and memory do not explain the slower machines

- Same fixed work (VSA_DET=1, 217,600 steps): native clang 5.9 s, the worker container's g++ 7.3 s at best, up to 11 s when other programs take the core (a container counts that time as its own). A search needs about 5 MB. The threefold gap to the other two machines is mostly their hardware.

### 2 Jan, 16:00: restarts from our records have stopped paying; repeated independent runs under test

- Restarts from a record: 0 wins in 509 home runs since the rebuild and 0 in 359 on Kaggle (rounds 45 and 46). The win path was tested end to end on an isolated copy (job server, worker, fitter, merge): five of five planted improvements came back, so the zero is real.
- Swap of shared numbers, final on Kaggle round 46 (16 pairs, from scratch): -0.69 +- 0.76 steps, not significant. Not rolled out.
- Two independent runs of one puzzle differ by 2.1 steps (standard deviation within a puzzle); the mean end is 4.0 above the record, puzzles differ by 1.5 (`methods/scr.py`). Normal-tail estimate of an end below the record: 3 % per run of 4,400 s over all puzzles, 5 to 7 % on the close ones. An estimate, not a result.
- Test started at home (`methods/mkind.py`, batch ind): ten close puzzles, four runs each from scratch and from 1.1. Rule set before the runs: about 4 wins expected in 80; 2 or more = the method goes to Kaggle and the home machines; 0 = closed. Reader `methods/indread.py`.
- Kaggle round 48 (`methods/mkround_ind.py`): from scratch against a start at 1.1 on 16 new records.
