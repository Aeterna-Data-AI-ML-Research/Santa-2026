# Santa 2026 Dev‑20 notebook

Keep all Kaggle revisions in the existing private notebook `moranzavdi/santa-2026-compact-basis-dev20`, numeric ID `151946065`. Update that notebook in place and preserve its URL and history.

- Edit `compact_basis.cpp`, `benchmark.py`, or the Markdown in `build_notebook.py`, then regenerate the notebook with `python3 santa_dev20/build_notebook.py /path/to/puzzles.csv /path/to/submission_124484.csv` from the workspace root. The generator pins both Kaggle IDs.
- The joint-hub experiment uses `regrow.cpp` and `hub_benchmark.py`. Supply its frozen anchor portfolio with `--hub-reference /path/to/submission_124483.csv` when rebuilding outside this workspace. Keep the standalone Dev‑20 reference and experimental warm-start fixture separate.
- The shifted-factor mode adds `factor_forest.hpp` and uses the same frozen joint-hub fixture. Keep the 1,000-puzzle competition submissions separate from the ten-puzzle notebook artifacts.
- Pass `--submission` and `--expected-score` when the full portfolio changes. The default Kaggle run verifies this portfolio and writes `submission.csv`. Log its Kaggle score and submission reference after submitting the saved version.
- For a strategy experiment, pass `--strategy santa_dev20/strategies/<name>.json`. The generator includes the frozen configuration and the reproducible search pilot in the same notebook. Record the standalone coverage and Kaggle submission separately in `STRATEGY_REPORT.md`.
- The register-snapshot experiment uses `snapshot_milp.py` and `bridge_catalog.cpp`. Keep the 124,481 checkpoint fixed when comparing search runs. Replay each replacement and the whole merged portfolio before publishing a lower score.
- Document scope, input and reference provenance, search limits, validation, artifacts, and limitations. Credit external code, ideas, and reused programs in the notebook, with source links and puzzle IDs where applicable. Record the measured result and Kaggle version for each solver or execution change.
- Use Kaggle Quick Save for documentation-only revisions after comparing executable cells with the last tested version. Run and verify the Dev‑20 artifacts for solver or runtime changes. Keep the official competition input attached and the notebook private.
