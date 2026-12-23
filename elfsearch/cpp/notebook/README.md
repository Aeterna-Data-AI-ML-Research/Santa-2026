# Our Kaggle notebook

`make_notebook.py` rebuilds the notebook from the live sources: `../vsa.cpp`, `../../elfsearch/*.py`, `../wins.jsonl`, `changelog.json`.

To publish a change:

1. Add a row to `changes` (and to `scores` after a submission) in `changelog.json`.
2. Run `python3 make_notebook.py --push`. It uploads a new **private** version and runs it.

`--minutes N` sets the search time on Kaggle (default 20).
