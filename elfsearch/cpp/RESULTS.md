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
