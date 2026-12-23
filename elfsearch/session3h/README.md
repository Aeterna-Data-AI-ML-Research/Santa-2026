# Santa 2026 · Three-hour unattended session

The user requested execution and a detailed in-chat review every 30 minutes. The original Israel time window is 14 Dec 2026, 08:37:45 through 11:37:45. The search cutoff is **11:17:45**, leaving 20 minutes for release and checks. Use the current thread and existing heartbeat only. The program uses fixed absolute times. No new donor solutions, peepholing or paid compute. No extra competition submission on a tie. Keep the one private notebook and its credited history.

## Each review

From the workspace root, run the following once per scheduled update.

```sh
date
python3 -B elfsearch/session3h/status.py --post
cat elfsearch/session3h/watch.json elfsearch/session3h/finalize.json
tail -6 elfsearch/session3h/cpu.log
```

Use the actual job logs and independently replayed total. Summarize elapsed time, time remaining, this interval and cumulative coverage, distinct rows saved and how many steps, CPU graph requests and scheduled results, Metal cuts, failed jobs vs ordinary rejected proposals, focus scored_0345, model comparison, current allocations and what changes next. Record significant decisions or failures in REVIEW.md. Avoid claiming improvement from recovered states, aggregate activity or repeated hits on one puzzle. The last official CSV is submission_124472.csv, scored 124,472 in v19 submission 59845842. The strict target of 123,999 needs 473 steps. A new official result supersedes the reference for submission decisions.

- First 20 minutes cover the two-arm 100-puzzle screen, then delayed reward fitting until minute 50. The population phase uses 50 puzzles to minute 90, then deep search uses 15 to minute 130, then exploitation to minute 160. CPU jobs start from the baseline and mix in verified archive candidates. The Metal worker alternates original and archived starts. Model refits use a rolling sample of up to 90,000 delayed credits. ID numbers divisible by five are held out, including the focus.
- The session controller updates its routing every ten minutes. To override future shares, write tune.json in this directory with keys weights (array in order hybrid, value, neural, deep), until (expiry epoch), and optional seconds (per job). Job time allocation is cumulative. Check decisions.jsonl at the next review. Favor independently verified gains. If none, evaluate novel states, successful scheduling, recoveries per worker minute and held-out predictive error before tuning. Keep some exploration.
- Check active locks, log freshness and reported PIDs. A stale watch.json (over 60 s) or finalize.json (over 90 s while waiting) merits investigation. Re-launch stopped processes with the commands below. Each has an exclusive lock. Screen ends at 200 completed jobs or 08:57:45. The watcher restarts CPU and screen only. Never start a search after cutoff. If cancelled, create STOP here, check outstanding jobs have drained, stop the heartbeat and skip release.
- Only Metal needs elevated device access. Run its command separately with require_escalated and a specific justification. If needed, rebuild the CPU binary via sh elfsearch/session3h/build.sh. Use ordinary running command sessions with a small yield time, not background nohup. No need to restart healthy workers. Metal exits slightly ahead of the search cutoff.

```sh
python3 -Bu elfsearch/session3h/watch.py >> elfsearch/session3h/watch.log 2>&1
python3 -Bu elfsearch/session3h/session.py >> elfsearch/session3h/cpu.log 2>&1
python3 -Bu elfsearch/session3h/gpu.py
python3 -Bu elfsearch/session3h/finalize.py >> elfsearch/session3h/finalize.log 2>&1
```

## Final publication and scoring

At the 150-minute check (about 11:08), send the detailed chat update immediately. Remain active through the release window. Wait until 11:18 Israel time for finalize.py, then check finalize.json, finalize.log, local_test.json and package.json. If the automatic finalizer failed, fix and run prepare.py then replay_notebook.py from this directory via python3 -Bu from the workspace root. If the controller died before the final replay, running session.py after cutoff will only checkpoint and close. The finalizer has no network access. Before cutoff, an eligible improvement may be frozen with prepare.py --snapshot followed by replay_notebook.py. These use verified.csv as a separate release snapshot. The --preview flag on each script writes only to /private/tmp/elf-3h/preview.

Review santa_dev20/AGENTS.md. Check the verified CSV hash and score, all four adaptive trials and 33 comparison trials. Inspect any shorter fresh result using common.validate, both checkers and the structural gate. Verify the metadata still points to the same private notebook moranzavdi/santa-2026-compact-basis-dev20 (ID 151946065). At session start its last version was v22. Confirm the latest version and recent official scores before publishing to avoid duplicates. Use the Kaggle CLI in an escalated request with a targeted justification. Example for a tie when the last version is still v22 follows.

```sh
uvx --cache-dir /private/tmp/santa-dev20-kaggle-cli-cache --with six --from kaggle==2.2.5 kaggle competitions submissions santa-2026 --page-size 20 --csv
python3 -Bu /private/tmp/santa_release_shared_helper.py 23 session3h elfsearch/session3h/verified.csv 124472 --skip-submit
```

The second command pushes that same notebook, polls the specific version and checks the downloaded CSV byte for byte. Use the actual next version and package score. Omit --skip-submit only for a strict improvement on the best official score after both local checks. Do not retry a push or submission without checking the remote state first. Verify Kaggle output in /private/tmp/santa-strategy-kaggle-v23 (or the actual version). Check strategy_evaluation.json, compare the Kaggle artifacts and confirm official score and reference on any new submission. Write the Kaggle outcome into both REPORT.md in this directory and santa_dev20/STRATEGY_REPORT.md. Include any changed search parameters and findings from REVIEW.md. Use the final check at about 11:38 for the closing chat report with links, and deactivate the original heartbeat. Never extend search beyond the original cutoff.

## Release completed at 11:21 Israel time

The above release steps have been completed. Do not push again or restart workers. Version 23 is COMPLETE, private and verified. No improvement, no new submission. For the closing scheduled check, review REPORT.md, remote_check.json, final checkpoint, running.json and finalize.json. Rerun python3 -B elfsearch/session3h/check_release.py --remote-version 23 --source /private/tmp/elf-3h/verified-v23 to verify the downloaded files. The search ended within the cutoff. At the final heartbeat give the overall outcome, include links to the same notebook, local report and verified CSV, and delete the heartbeat.
