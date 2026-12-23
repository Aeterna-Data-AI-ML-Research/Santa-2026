# Reproduce the six-phase Santa study

Read [the report](REPORT.md) first. Run these commands from the current folder, `elfsearch/six`. Use absolute build paths. The repository supplies the frozen fixtures and fitted text weights. The original workspace contains the official puzzles in `../puzzles.csv` and the reference portfolio in `../../submission_124472.csv`.

## Replay stored results

```sh
python3 -B summarize.py
python3 -B check_export.py /private/tmp/santa-strategy-kaggle-v22
```

The first command replays all 111 local focus outcomes, 400 historical trials and two 1,000-row screens. It regenerates the study JSON under `santa_dev20/strategies`. The second requires the downloaded notebook directory containing both the submission CSV and diagnostic JSON. The two diagnostic copies next to this file are named `kaggle_v22.json` and `local_v22.json`.

## Repeat timed comparisons

Use Python 3.12 or later and a C++20 compiler. The shell scripts use Clang. Download Sefa Çiçek's Apache-2.0 comparator to the build directory. Its source hash is checked in hybrid.sh. A changed upstream file requires separate review and rebenchmarking. No program bank is required.

```sh
kaggle datasets download sefacicek46/santa-2026-hyperwalk-programs-127988 -f hyperwalk.cpp -p /private/tmp/s6 --unzip
sh schedule.sh /private/tmp/s6 /private/tmp/s6/repeat
python3 -B run.py focus /private/tmp/s6/repeat24 --modes hw hybrid refined neural --build /private/tmp/s6/hybrid --time 24 --seeds 1921 --workers 4
python3 -B run.py study /private/tmp/s6/repeat50 --modes hw base tree pop neural graph rl hybrid --build /private/tmp/s6/hybrid --time 1.5
python3 -B run.py live /private/tmp/s6/neural1000 --modes neural --build /private/tmp/s6/hybrid --time 0.32 --workers 4
python3 -B run.py live /private/tmp/s6/mixed1000 --modes hybrid --build /private/tmp/s6/hybrid --time 0.40 --workers 6
```

The original run rotated mode order within each batch. Controls, learned variants, the mixed search and the follow-up were launched in separate batches. The repeat command groups all modes in one batch. Expect timing variation. The fixed JSONL logs preserve original outcomes, wall times and candidate programs. For ties, use the corresponding fixture. Check the flags and the seed lists before comparing.

## Refit in an experiment copy

Training used Python 3.12.4, NumPy 2.5.5, scikit-learn 1.10.0 and PyTorch 2.15.0. To avoid overwriting the frozen model weights, use a separate copy of the study directory alongside the original. The scalar model inference code requires no Python ML dependencies.

```sh
mkdir -p /private/tmp/s6/data
tar -xzf attempts.tar.gz -C /private/tmp/s6/data
python3 -B fit.py /private/tmp/s6/data
python3 -B refit.py /private/tmp/s6/data
```

To regenerate the logs from the earlier input programs instead, use a new output path. The timed utility label depends on hardware speed. The official reference programs are loaded by the parent process for evaluation and are excluded from the training subprocess input.

```sh
sh build.sh /private/tmp/s6
python3 -B run.py train /private/tmp/s6/new/train --count 1000 --workers 6
python3 -B run.py val /private/tmp/s6/new/val --count 400 --workers 6
```

The six-phase notebook is generated from the workspace root by the command below. It uses the original private notebook ID.

```sh
python3 -B santa_dev20/build_notebook.py elfsearch/puzzles.csv submission_124484.csv --submission submission_124472.csv --expected-score 124472 --strategy santa_dev20/strategies/six_phase.json
```
