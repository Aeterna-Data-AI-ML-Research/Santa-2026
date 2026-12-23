"""Regenerate the documented benchmark for its existing private Kaggle notebook."""
import argparse
import base64
import gzip
import hashlib
import json
from pathlib import Path
from textwrap import dedent, indent, wrap

from benchmark import DEV20_IDS, measured_baseline, read_puzzles
from hub_benchmark import HUB_IDS, read_hub_fixture
from portfolio import verify_portfolio


KAGGLE_NOTEBOOK = "moranzavdi/santa-2026-compact-basis-dev20"
KAGGLE_NOTEBOOK_ID = 151946065
KAGGLE_TITLE = "Santa 2026 Compact Basis Dev20"
NOTEBOOK_FILE = "compact-basis-dev20.ipynb"
STRATEGY_TITLES = {
    "codebook": ("v8", "Strategy 3 · CMA-ES codebook tuning"),
    "routing": ("v9", "Strategy 5 · Supervised family routing"),
    "value": ("v10", "Strategy 1 · Learned basis search"),
    "expert": ("v11", "Strategy 2 · Register-aware expert iteration"),
    "macro": ("v12", "Strategy 4 · Learned macro reconstruction"),
    "snapshot": ("v14", "Register snapshots and MILP"),
}
STRATEGY_CREDITS = {
    "codebook": "[Nikolaus Hansen's CMA-ES tutorial](https://arxiv.org/abs/1604.00772)",
    "routing": "[Kaggle's labelled practice puzzle data](https://www.kaggle.com/competitions/santa-2026/data?select=practice_puzzles.csv)",
    "value": "[Kaggle's practice puzzle data](https://www.kaggle.com/competitions/santa-2026/data?select=practice_puzzles.csv)",
    "expert": "[Mankowitz et al., AlphaDev](https://www.nature.com/articles/s41586-023-06004-9)",
    "macro": "[Auer, Cesa-Bianchi, and Fischer's UCB paper](https://doi.org/10.1023/A:1013689704352)",
}


def markdown(text):
    return {"cell_type": "markdown", "metadata": {},
            "source": dedent(text).strip().splitlines(keepends=True)}


def code(text):
    compile(text, "<notebook cell>", "exec")
    return {"cell_type": "code", "metadata": {}, "execution_count": None,
            "outputs": [], "source": text.splitlines(keepends=True)}


def compact_reference_cell(text):
    return code("if RUN_COMPACT_REFERENCE:\n" + indent(text, "    "))


def snapshot_cells(folder, outcome):
    notes = "\n\n".join(outcome["notes"])
    source = (folder / "snapshot_milp.py").read_text(encoding="utf-8").split("\ndef main():", 1)[0]
    source = source.replace("from benchmark import DEV20_IDS, ElfVM, compile_engine, read_puzzles\n", "")
    source = source.replace("from portfolio import SCORED_IDS, verify_portfolio\n", "")
    native = (folder.parent / "bridge_catalog.cpp").read_text(encoding="utf-8")
    fixture = json.dumps(outcome["fixture"], separators=(",", ":")).encode("ascii")
    payload = base64.b64encode(gzip.compress(fixture, mtime=0)).decode("ascii")
    return [
        markdown("""
            ## Register snapshots and MILP

            Each experiment keeps the original prefix and suffix. The optimizer starts from
            the actual register contents at the cut and restores every register the suffix
            reads before overwriting. HiGHS selects arithmetic recipes for a whole region.
            The fixed-order model also limits liveness at interior checkpoints. Complete
            candidate programs then pass exact replay before they can enter the portfolio.
            [Open Frontier v22](https://www.kaggle.com/code/ozertuu/santa-2026-open-frontier-lb-124-481)
            · [HiGHS documentation](https://ergo-code.github.io/HiGHS/stable/)
        """),
        markdown(notes),
        code(source),
        code(
            "import base64\n"
            "import gzip\n"
            "import scipy\n"
            "snap_source = WORK / 'snapshot_catalog.cpp'\n"
            "snap_engine = WORK / 'snapshot_catalog'\n"
            "snap_source.write_text(" + repr(native) + ", encoding='utf-8')\n"
            "compile_engine(snap_source, snap_engine)\n"
            "snap_fixtures = json.loads(gzip.decompress(base64.b64decode(" + repr(payload) + ")))\n"
            "snap_puzzles = read_puzzles(data_path, snap_fixtures['cases'])\n"
            "snap_settings = " + repr(outcome["settings"]) + "\n"
            "snap_metrics = Counter()\n"
            "snap_wins = {}\n"
            "for key, item in snap_fixtures['cases'].items():\n"
            "    puzzle_id, result, metrics = search_case((snap_puzzles[key], item['program'],\n"
            "                                               item['donors'], snap_engine, snap_settings))\n"
            "    snap_metrics.update(metrics)\n"
            "    if result is not None:\n"
            "        snap_wins[puzzle_id] = len(item['program']) - len(result)\n"
            "control = snap_fixtures['control']\n"
            "control_puzzle = read_puzzles(data_path, [control['id']])[control['id']]\n"
            "control_result = check_known_rebuild(control_puzzle, control['before'], control['known'])\n"
            "snap_audit = {'puzzles': len(snap_puzzles), 'scipy': scipy.__version__,\n"
            "              'stats': dict(snap_metrics), 'wins': snap_wins, 'known_control': control_result}\n"
            "(WORK / 'strategy_evaluation.json').write_text(json.dumps(snap_audit, indent=2), encoding='utf-8')\n"
            "print(json.dumps(snap_audit, indent=2))\n"
        ),
    ]


def six_target_cells(folder, outcome):
    source = (folder / "six_target_rebuild.py").read_text(encoding="utf-8").split("\ndef main():", 1)[0]
    for line in ("from benchmark import ElfVM, compile_engine, read_puzzles\n",
                 "from macro_strategy import emit_graph\n",
                 "from portfolio import SCORED_IDS, verify_portfolio\n"):
        source = source.replace(line, "")
    macro = (folder / "macro_strategy.py").read_text(encoding="utf-8")
    scheduler = "def emit_graph" + macro.split("\ndef emit_graph", 1)[1].split("\ndef repair", 1)[0]
    native = (folder / "six_target.cpp").read_text(encoding="utf-8")
    fixture = json.dumps(outcome["fixture"], separators=(",", ":")).encode("ascii")
    packed = base64.b64encode(gzip.compress(fixture, mtime=0)).decode("ascii")
    payload = "(\n" + "".join(f"    {line!r}\n" for line in wrap(packed, 96)) + ")"
    return [
        markdown("""
            ## Six-target dependency rebuild

            Trace each register read to its producer. Rank six-target groups by the number
            of instructions they use exclusively. Keep two branches and reconstruct four
            around the dependency graph for every other target. Search exact shifted
            products and expose intermediate values that could also supply other branches.
            Reconcile shared arithmetic recipes across the complete graph before register
            scheduling. The verifier replays each proposed replacement with 48 registers
            and requires a shorter row, at least 12 new values, and at least four target
            cones with new dependencies.

            Bonoron (minoriendou) published the search strategy and the 174-to-173
            improvement on liuyfu's `scored_0120` row from Ishan Karnick's collection.
            The publication describes the offline GPU search. This CPU implementation
            uses independently written search and prioritization code with the workspace
            register scheduler and replay verifier. The known `scored_0120` replay serves
            as the historical control.
            [Bonoron's notebook](https://www.kaggle.com/code/minoriendou/santa-2026-124-479-six-targets-one-step-saved)
            · [Ishan Karnick's frontier v1649](https://www.kaggle.com/datasets/ishankarnick/santa-2026-frontier-programs/versions/1649)
        """),
        markdown("\n\n".join(outcome["notes"])),
        code(source + "\n\n" + scheduler),
        code(
            "import base64\n"
            "import gzip\n"
            "from concurrent.futures import ThreadPoolExecutor\n"
            "six_source = WORK / 'six_target.cpp'\n"
            "six_engine = WORK / 'six_target'\n"
            "six_source.write_text(" + repr(native) + ", encoding='utf-8')\n"
            "compile_engine(six_source, six_engine)\n"
            "six_fixture = json.loads(gzip.decompress(base64.b64decode(" + payload + ")))\n"
            "six_puzzles = read_puzzles(data_path, six_fixture['cases'])\n"
            "six_profiles = " + repr(outcome["profiles"]) + "\n"
            "six_metrics, six_results, six_wins = Counter(), {}, {}\n"
            "for profile, config in six_profiles.items():\n"
            "    case_ids = config['ids'] or list(six_puzzles)\n"
            "    six_cases = [(six_puzzles[key], six_fixture['cases'][key]['program'],\n"
            "                  six_fixture['cases'][key]['donors'], six_engine, config['settings'])\n"
            "                 for key in case_ids]\n"
            "    profile_stats = Counter()\n"
            "    case_results = {}\n"
            "    with ThreadPoolExecutor(max_workers=2) as pool:\n"
            "        for key, program, stats in pool.map(run_case, six_cases):\n"
            "            update_totals(six_metrics, stats)\n"
            "            update_totals(profile_stats, stats)\n"
            "            case_results[key] = stats\n"
            "            if program is not None:\n"
            "                saved = len(six_fixture['cases'][key]['program']) - len(program)\n"
            "                if key not in six_wins or saved > six_wins[key]['saved']:\n"
            "                    six_wins[key] = {'program': program, 'saved': saved}\n"
            "    six_results[profile] = {'settings': config['settings'], 'stats': dict(profile_stats),\n"
            "                            'cases': case_results}\n"
            "six_control = six_fixture['control']\n"
            "six_control_puzzle = read_puzzles(data_path, [six_control['id']])[six_control['id']]\n"
            "six_report = {'puzzles': len(six_puzzles), 'stats': dict(six_metrics),\n"
            "              'results': six_results, 'wins': six_wins, 'known_control':\n"
            "              known_control(six_control_puzzle, six_control['before'], six_control['known'])}\n"
            "(WORK / 'strategy_evaluation.json').write_text(json.dumps(six_report, indent=2), encoding='utf-8')\n"
            "print(json.dumps({key: six_report[key] for key in ('puzzles', 'stats', 'known_control')}, indent=2))\n"
        ),
    ]


def frontier_lever_cells(folder, outcome):
    tracing = (folder / "six_target_rebuild.py").read_text(encoding="utf-8")
    trace = "def numeric_trace" + tracing.split("\ndef numeric_trace", 1)[1].split("\ndef distinct_recipes", 1)[0]
    audit = (folder / "frontier_audit.py").read_text(encoding="utf-8")
    audit = audit.replace("from benchmark import ElfVM\n", "")
    audit = audit.replace("from six_target_rebuild import numeric_trace\n", "")
    controls = json.dumps(outcome["fixture"], separators=(",", ":")).encode("ascii")
    payload = base64.b64encode(gzip.compress(controls, mtime=0)).decode("ascii")
    packed = "(\n" + "".join(f"    {line!r}\n" for line in wrap(payload, 96)) + ")"
    return [
        markdown("\n\n".join(outcome["notes"])),
        code(audit + "\n\n" + trace),
        code(
            "import base64\n"
            "import gzip\n"
            "frontier_controls = json.loads(gzip.decompress(base64.b64decode(" + packed + ")))\n"
            "frontier_puzzles = read_puzzles(data_path, frontier_controls)\n"
            "frontier_audit = {key: audit_replacement(frontier_puzzles[key], case['before'], case['after'])\n"
            "                  for key, case in frontier_controls.items()}\n"
            "if frontier_audit != " + repr(outcome["inventory"]) + ":\n"
            "    raise ValueError('Frontier structural audit differs from the frozen local results')\n"
            "frontier_summary = {'audit': frontier_audit, 'holdout': " + repr(outcome["history_backtest"]) + ",\n"
            "                    'local_search': " + repr(outcome["search_summary"]) + "}\n"
            "(WORK / 'strategy_evaluation.json').write_text(json.dumps(frontier_summary, indent=2), encoding='utf-8')\n"
            "print(json.dumps(frontier_summary, indent=2))\n"
        ),
    ]


def gpu_helper_cells(folder, outcome):
    source = (folder / "shared_helper.py").read_text(encoding="utf-8").split("\ndef main():", 1)[0]
    for line in ("from benchmark import ElfVM, Puzzle, read_puzzles\n", "from macro_strategy import emit_graph\n",
                 "from portfolio import verify_portfolio\n", "from six_target_rebuild import numeric_trace, read_program_rows\n"):
        source = source.replace(line, "")
    macro = (folder / "macro_strategy.py").read_text(encoding="utf-8")
    scheduler = "def emit_graph" + macro.split("\ndef emit_graph", 1)[1].split("\ndef repair", 1)[0]
    tracing = (folder / "six_target_rebuild.py").read_text(encoding="utf-8")
    trace = "def numeric_trace" + tracing.split("\ndef numeric_trace", 1)[1].split("\ndef distinct_recipes", 1)[0]
    native = (folder / "shared_helper_gpu.kernels").read_text(encoding="utf-8")
    payload = base64.b64encode(gzip.compress(json.dumps(outcome["fixture"], separators=(",", ":")).encode(),
                                             mtime=0)).decode("ascii")
    packed = "(\n" + "".join(f"    {line!r}\n" for line in wrap(payload, 96)) + ")"
    return [
        markdown("\n\n".join(outcome["notes"])),
        code(source + "\n\n" + scheduler + "\n\n" + trace),
        code(
            "import base64\n"
            "import gzip\n"
            "gpu_source = " + repr(native) + "\n"
            "gpu_fixture = json.loads(gzip.decompress(base64.b64decode(" + packed + ")))\n"
            "gpu_settings = " + repr(outcome["settings"]) + "\n"
            "try:\n"
            "    import cupy\n"
            "    gpu_available = cupy.cuda.runtime.getDeviceCount() > 0\n"
            "except (ImportError, RuntimeError):\n"
            "    gpu_available = False\n"
            "gpu_reference = ReferenceSearch()\n"
            "gpu_backend = CudaSearch(gpu_source) if gpu_available else gpu_reference\n"
            "gpu_puzzles = read_puzzles(data_path, gpu_fixture['rows'])\n"
            "if not gpu_available:\n"
            "    gpu_settings.update(one_cap=96, cuts=1, rounds=1)\n"
            "gpu_metrics, gpu_rows = Counter(), []\n"
            "gpu_control_hits = 0\n"
            "gpu_rng = random.Random(42)\n"
            "for _ in range(20):\n"
            "    roots = tuple(sorted(gpu_rng.sample(range(2, 48), 8)))\n"
            "    wanted = gpu_rng.randrange(800, 3800)\n"
            "    trial = Cut(wanted, {wanted}, roots, 4)\n"
            "    prepared, catalogue = input_catalogue(trial, 10000, 150, 42)\n"
            "    witnesses, counts = gpu_backend.search(trial, prepared, 10000, 100000)\n"
            "    if counts != gpu_reference.search(trial, prepared, 10000, 100000)[1]:\n"
            "        raise ValueError('GPU witnesses differ from the CPU reference')\n"
            "    for witness in witnesses:\n"
            "        for op, a, b, v in candidate_plan(witness, trial, prepared, catalogue, 10000).values():\n"
            "            actual = a+b if op=='+' else a-b if op=='-' else a*b if op=='*' else a//b\n"
            "            if actual != v or (op == '/' and a % b):\n"
            "                raise ValueError('A GPU witness failed exact arithmetic replay')\n"
            "    gpu_control_hits += counts[0]\n"
            "for key, program in gpu_fixture['rows'].items():\n"
            "    row = search_case(gpu_puzzles[key], program, gpu_backend, gpu_settings)\n"
            "    gpu_metrics.update(row['stats'])\n"
            "    gpu_rows.append(row)\n"
            "gpu_audit = {'backend': gpu_backend.name, 'controls': 20, 'control_hits': gpu_control_hits,\n"
            "             'shared_helper_control': shared_helper_control(gpu_backend),\n"
            "             'settings': gpu_settings, 'metrics': dict(gpu_metrics), 'rows': gpu_rows}\n"
            "(WORK / 'strategy_evaluation.json').write_text(json.dumps(gpu_audit, indent=2), encoding='utf-8')\n"
            "print(json.dumps({k: v for k, v in gpu_audit.items() if k != 'rows'}, indent=2))\n"
        ),
    ]


def residual_cells(folder, outcome):
    """Replay the full paired experiment and run a fresh reduced timing trial."""
    project = folder.parent / "elfsearch"
    native = (project / "residual.cpp").read_text()
    if hashlib.sha256(native.encode()).hexdigest() != outcome["engines"]["residual"]["sha256"]:
        raise ValueError("Re-run benchmarks for the changed solver before publishing.")
    common = (project / "compare.py").read_text()
    common = common[common.index("def encode("):common.index("def main():")]
    packed = base64.b64encode(gzip.compress(json.dumps(outcome, separators=(",", ":")).encode(),
                                          mtime=0)).decode()
    encoded = "(\n" + "".join(f"    {line!r}\n" for line in wrap(packed, 96)) + ")"
    return [
        markdown("\n\n".join(outcome["notes"])),
        code("import base64, gzip, hashlib, statistics, tempfile\n" + common +
             "study = json.loads(gzip.decompress(base64.b64decode(" + encoded + ")))\n"
             "p = read_puzzles(data_path, [study['puzzle']])[study['puzzle']]\n" +
             dedent("""
                for case, item in study['cases'].items():
                    assert len(item['program']) == item['steps']
                    assert ElfVM.verify(p, item['program']) == item['peak']
                    assert hashlib.sha256(encode(p, item['program']).encode()).hexdigest() == item['sha256']
                assert len(study['runs']) == 51
                for row in study['runs'] + study['handoff']['runs']:
                    assert len(row['program']) == row['steps']
                    assert ElfVM.verify(p, row['program']) == row['peak']
                for case in study['cases']:
                    for name in study['engines']:
                        short = [r for r in study['runs'] if r['case'] == case
                                 and r['engine'] == name and r['budget'] == 8]
                        assert sorted(r['seed'] for r in short) == list(range(101, 106))
                        print(case, name, 'median', statistics.median(r['steps'] for r in short),
                              'best', min(r['steps'] for r in short))
             """).lstrip()),
        markdown("""
            ### Fresh CPU comparison

            The attached HYPERWALK dataset supplies only the comparator source. The cell checks its
            SHA‑256 before compilation. Each executable receives one input program at a time, with
            no access to any variant bank through its arguments. Set the time budget and seed below
            for a longer run. Machine speed and scheduling affect time-limited results. A personal
            best in the trial goes into the diagnostic JSON for review. The score export stays fixed.
        """),
        code("residual_source = " + repr(native) + "\n" + dedent("""
            TRIAL_SECONDS, TRIAL_SEED = 4, 207
            candidates = sorted(Path('/kaggle/input').rglob('hyperwalk.cpp'))
            source_path = next((f for f in candidates if hashlib.sha256(f.read_bytes()).hexdigest()
                                == study['engines']['hyperwalk']['sha256']), None)
            if source_path is None:
                raise RuntimeError('The attached HYPERWALK source is missing or changed. Check its SHA-256.')
            trial = []
            with tempfile.TemporaryDirectory() as tmp:
                src = Path(tmp) / 'residual.cpp'
                src.write_text(residual_source)
                assert hashlib.sha256(src.read_bytes()).hexdigest() == study['engines']['residual']['sha256']
                for engine, path in [('residual', src), ('hyperwalk', source_path)]:
                    exe = Path(tmp) / engine
                    subprocess.run(['g++', *study['compile_flags'], str(path), '-o', str(exe)], check=True)
                    for label, fixture in study['cases'].items():
                        record = run_one(p, fixture['program'], exe, study['engines'][engine]['flags'],
                                         TRIAL_SECONDS, TRIAL_SEED)
                        record.update(engine=engine, case=label)
                        trial.append(record)
                        print(engine, label, fixture['steps'], '→', record['steps'], 'peak', record['peak'])
            audit = dict(puzzle=p.id, local_replays=len(study['runs']), rows=trial)
            (WORK / 'strategy_evaluation.json').write_text(json.dumps(audit, indent=2))
        """).lstrip()),
    ]


def six_phase_cells(folder, outcome):
    project = folder.parent / "elfsearch"
    case = project / "six"
    common = (project / "compare.py").read_text()
    common = common[common.index("def encode("):common.index("def run_one(")]
    for name, digest in outcome["hashes"].items():
        path = project / name if name == "residual.cpp" else case / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("Source has changed since the study was packaged")
    packed = base64.b64encode(gzip.compress(json.dumps(outcome,separators=(",",":")).encode(),mtime=0)).decode()
    encoded = "(\n" + "".join(f"    {line!r}\n" for line in wrap(packed,96)) + ")"
    blob = code("import gzip, base64\nstudy = json.loads(gzip.decompress(base64.b64decode(" + encoded + ")))\n")
    blob["metadata"]["jupyter"] = {"source_hidden": True}
    session = outcome.get("adaptive_session")
    trial_source = (case / "notebook.py").read_text()
    extra = []
    if session:
        # Keep benchmark.audit callable for the optional compact reference.
        trial_source = trial_source.replace("audit=dict(", "trial_audit=dict(").replace("dumps(audit,", "dumps(trial_audit,")
        extra = [markdown("""### Rerun the four adaptive searches

Each mode starts from the same 186-step program for `scored_0345` with seed 24681
and a two-second budget. These are execution checks on Kaggle CPU. The longer
local search also used an archive, repeated model fits and a separate Metal worker.
The audit records the new outputs separately so they can be reviewed before merging."""),
                 code((project / "session3h" / "notebook.py").read_text())]
    return [markdown("\n\n".join(outcome["notes"])),blob,
            markdown("""
                ### Replay and fresh CPU comparisons

                The next cell replays every frozen focus result, then compiles all modes and runs
                a one-second search per case with a new seed. The trial JSON is separate from the
                competition export. The two HYPERWALK integrations use the pinned public source
                attached above. All other new modes use the original local reconstruction engine.
                Hardware speed and the time spent finishing a schedule can change timed results."""),
            code(common + trial_source)] + extra


def strategy_cells(folder, outcome, native_source, reference):
    name = outcome["strategy"]
    if name in ("residual", "six_phase"):
        credits = json.loads((folder / "strategies" / "frontier_levers.json").read_text())["notes"]
        return [markdown("## Portfolio attribution\n\n" + "\n\n".join(credits[1:3]).replace("The attached", "The"))] + (six_phase_cells(folder, outcome) if name == "six_phase" else residual_cells(folder, outcome))
    if name == "snapshot":
        return snapshot_cells(folder, outcome)
    if name == "six_target":
        return six_target_cells(folder, outcome)
    if name == "frontier_levers":
        return frontier_lever_cells(folder, outcome)
    if name == "gpu_shared_helper":
        return gpu_helper_cells(folder, outcome)
    _, title = STRATEGY_TITLES[name]
    summary = outcome["summary"]
    notes = "\n\n".join(outcome.get("notes", ()))
    evidence = summary["verified"]
    scored = summary["on_reference"]
    ops = summary["ops"]
    baseline = summary["reference_ops"]
    wins = len(summary["wins"])
    description = (f"The local macro pilot replayed all {evidence} starting programs. "
                   f"The best verified portfolio for these {scored} puzzles used {ops:,} instructions "
                   f"against {baseline:,} reference instructions with {wins} shorter replacements."
                   if name == "macro" else
                   f"The local pilot replayed {evidence} of {summary['puzzles']} candidate programs. "
                   f"On the {scored} completed Dev‑20 cases, it used {ops:,} instructions against "
                   f"{baseline:,} reference instructions and produced {wins} strictly shorter programs.")
    sections = [markdown(f"""
        ## {title}

        {description}
        The score validation above covers the full verified portfolio. This experiment
        records its individual candidates in `strategy_evaluation.json`.

        {STRATEGY_CREDITS[name]}
    """)]
    if notes:
        sections.append(markdown(notes))
    if name == "macro":
        macro = (folder / "macro_strategy.py").read_text(encoding="utf-8").split("\ndef main():", 1)[0]
        macro = macro.replace("from benchmark import DEV20_IDS, ElfVM, compile_engine, read_puzzles\n", "")
        native = (folder.parent / "bridge_catalog.cpp").read_text(encoding="utf-8")
        fixtures = json.dumps(outcome["macro_fixture"], separators=(",", ":")).encode()
        payload = base64.b64encode(gzip.compress(fixtures, mtime=0)).decode()
        sections.extend([
            code(macro),
            code(
                "from concurrent.futures import ThreadPoolExecutor\n"
                "import base64\n"
                "import gzip\n"
                "macro_source = WORK / 'macro_bridge.cpp'\n"
                "macro_engine = WORK / 'macro_bridge'\n"
                "macro_source.write_text(" + repr(native) + ", encoding='utf-8')\n"
                "compile_engine(macro_source, macro_engine)\n"
                "macro_programs = json.loads(gzip.decompress(base64.b64decode(" + repr(payload) + ")))\n"
                "macro_puzzles = read_puzzles(data_path, macro_programs)\n"
                "macro_tree = " + repr(outcome["metrics"]["tree"]) + "\n"
                "macro_cases = [(macro_puzzles[k], v, macro_engine, macro_tree, False)\n"
                "               for k, v in macro_programs.items()]\n"
                "with ThreadPoolExecutor(max_workers=4) as executor:\n"
                "    macro_trials = list(executor.map(cut_task, macro_cases))\n"
                "macro_checks = [{'id': k, 'cuts': rows, 'program': plan,\n"
                "                 'saved': len(macro_programs[k]) - len(plan) if plan else 0}\n"
                "                for k, _, rows, plan in macro_trials]\n"
                "macro_stats = {'cut_count': sum(len(row['cuts']) for row in macro_checks),\n"
                "               'wins': {row['id']: row['saved'] for row in macro_checks if row['saved']}}\n"
                "(WORK / 'strategy_evaluation.json').write_text(\n"
                "    json.dumps({'summary': macro_stats, 'results': macro_checks}, indent=2),\n"
                "    encoding='utf-8')\n"
                "print(json.dumps(macro_stats, indent=2))\n"
            ),
        ])
        return sections
    helpers = (folder / "strategy_common.py").read_text(encoding="utf-8")
    helpers = helpers.replace("from benchmark import compile_engine, read_puzzles, solve\n", "")
    sections.append(code(helpers))
    sections.append(code(
        "import json\n"
        "strategy_source = WORK / 'strategy_engine.cpp'\n"
        "strategy_engine = WORK / 'strategy_engine'\n"
        "strategy_source.write_text(" + repr(native_source) + ", encoding='utf-8')\n"
        "compile_engine(strategy_source, strategy_engine)\n"
        "strategy_model = WORK / 'strategy_model.txt'\n"
        "strategy_model.write_text(" + repr(outcome.get("model", "")) + ", encoding='utf-8')\n"
        "strategy_configurations = " + repr(outcome["configurations"]) + "\n"
        "strategy_results = evaluate_strategy(data_path, strategy_engine, strategy_configurations,\n"
        "                                     strategy_model, workers=4)\n"
        "strategy_statistics = strategy_summary(strategy_results, " + repr(reference) + ")\n"
        "(WORK / 'strategy_evaluation.json').write_text(\n"
        "    json.dumps({'summary': strategy_statistics, 'results': strategy_results}, indent=2),\n"
        "    encoding='utf-8')\n"
        "print(json.dumps(strategy_statistics, indent=2))\n"
    ))
    return sections


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("puzzles", type=Path)
    cli.add_argument("baseline", type=Path)
    cli.add_argument("--hub-reference", type=Path,
                     default=Path(__file__).resolve().parent.parent / "submission_124483.csv")
    cli.add_argument("--submission", type=Path,
                     default=Path(__file__).resolve().parent.parent / "submission_124479.csv")
    cli.add_argument("--expected-score", type=int, default=124479)
    cli.add_argument("--strategy", type=Path,
                     help="include a locally measured standalone strategy and its Kaggle rerun")
    cli.add_argument("--preview-dir", type=Path, help="write a local test build here")
    args = cli.parse_args()
    folder = Path(__file__).resolve().parent
    outcome = json.loads(args.strategy.read_text(encoding="utf-8")) if args.strategy else None
    has_six_target = outcome is not None and outcome["strategy"] == "six_target"
    has_frontier_levers = outcome is not None and outcome["strategy"] == "frontier_levers"
    has_six_phase = outcome is not None and outcome["strategy"] == "six_phase"
    has_residual = has_six_phase or (outcome is not None and outcome["strategy"] == "residual")
    has_gpu_helper = outcome is not None and outcome["strategy"] == "gpu_shared_helper"
    destination = args.preview_dir or folder / "kaggle"
    destination.mkdir(exist_ok=True)
    metadata_path = destination / "kernel-metadata.json"
    if metadata_path.exists():
        previous = json.loads(metadata_path.read_text(encoding="utf-8"))
        if (previous.get("id") != KAGGLE_NOTEBOOK
                or previous.get("id_no", KAGGLE_NOTEBOOK_ID) != KAGGLE_NOTEBOOK_ID):
            raise ValueError("Existing metadata points to a different Kaggle notebook")

    source = (folder / "compact_basis.cpp").read_text(encoding="utf-8")
    python = (folder / "benchmark.py").read_text(encoding="utf-8").split("\ndef main():", 1)[0]
    puzzles = read_puzzles(args.puzzles)
    reference = measured_baseline(args.baseline, puzzles)
    if sum(reference[key]["ops"] for key in DEV20_IDS) != 4549:
        raise ValueError("The verified Dev-20 reference must total 4,549 instructions")
    data_sha = hashlib.sha256(args.puzzles.read_bytes()).hexdigest()
    source_sha = hashlib.sha256(source.encode("utf-8")).hexdigest()
    hub_source = (folder.parent / "regrow.cpp").read_text(encoding="utf-8")
    factor_header = (folder.parent / "factor_forest.hpp").read_text(encoding="utf-8")
    hub_source = hub_source.replace('#include "factor_forest.hpp"',
                                    factor_header.removeprefix("#pragma once\n"), 1)
    hub_python = (folder / "hub_benchmark.py").read_text(encoding="utf-8")
    hub_python = hub_python.split("\ndef main():", 1)[0].replace(
        "from benchmark import ElfVM, compile_engine, read_puzzles\n", "")
    hub_puzzles = read_puzzles(args.puzzles, HUB_IDS)
    hub_fixture = read_hub_fixture(args.hub_reference, hub_puzzles)
    hub_source_sha = hashlib.sha256(hub_source.encode("utf-8")).hexdigest()
    hub_fixture_sha = hashlib.sha256(json.dumps(hub_fixture, separators=(",", ":"),
                                               sort_keys=True).encode("utf-8")).hexdigest()
    submission = args.submission.read_bytes()
    score = verify_portfolio(args.puzzles, submission, args.expected_score)
    submission_sha = hashlib.sha256(submission).hexdigest()
    packed = base64.b64encode(gzip.compress(submission, mtime=0)).decode("ascii")
    payload = code("PORTFOLIO_BASE64 = (\n"
                   + "".join(f"    {line!r}\n" for line in wrap(packed, 96)) + ")\n")
    payload["metadata"]["jupyter"] = {"source_hidden": True}
    verifier = (folder / "portfolio.py").read_text(encoding="utf-8").replace(
        "from benchmark import ElfVM, read_puzzles\n", "")

    cells = [
        markdown("""
            # Santa 2026 · Compact basis on Dev‑20

            Can a compact arithmetic basis and joint quotient–remainder planning shorten the
            programs for 20 independent Elf Calculator puzzles? Lower total instruction counts
            are better. This notebook evaluates one standalone constructor on a fixed development
            sample. The default run verifies and exports the full competition portfolio.
            Enable the benchmark settings below to reproduce earlier search experiments.

            **Measured result (Kaggle v2).** All 20 programs passed independent replay. The constructor
            used **8,198 instructions** against a **4,549-instruction reference**, with zero puzzle
            wins and zero register spills. Target construction accounted for 7,563 instructions
            and basis setup accounted for 635. The experiment fell short of its goal of saving
            40 instructions on Dev‑20.
        """),
        *([markdown(f"""
            **Latest experiment.** The [six-target dependency rebuild](#Six-target-dependency-rebuild)
            screens the portfolio for groups with replaceable branches and reruns a frozen
            sample here. The score export verifies **{score:,} instructions across 1,000 puzzles**.
        """)] if has_six_target else []),
        *([markdown(f"""
            **Latest result.** The default Kaggle run replays and exports a **{score:,}-instruction**
            portfolio. The frontier audit below attributes the changed rows, tests what the
            old value inventories could represent, and records a local value-set search pilot.
        """)] if has_frontier_levers else []),
        *([markdown(f"""
            **Latest experiment.** This notebook tests GPU reconstruction of shared internal
            helpers. The score export replays **{score:,} instructions across 1,000 puzzles**.
        """)] if has_gpu_helper else []),
        *([markdown("""
            **Latest experiment.** We compared a new multi-target solver with Sefa Çiçek’s
            HYPERWALK on `scored_0345`. The experiment replays 51 local trials, then runs a
            fresh CPU comparison. The 1,000-row score export remains separate.
        """)] if has_residual and not has_six_phase else []),
        *([markdown("""
            **Latest experiment.** We trained on 100,000 rebuild attempts, tested the learned
            search on three starting programs for `scored_0345`, and screened 1,000 scored rows.
            The six-phase study below reports the controls and the separate portfolio result.
        """)] if has_six_phase and "adaptive_session" not in outcome else []),
        *([markdown(f"""
            **Latest experiment.** We compared population search, delayed rewards, neural
            factor proposals and larger target groups, alongside a local GPU search for
            shared helpers. The adaptive search section reports the verified local results.
            The full export replays **{score:,} instructions across 1,000 puzzles**.
        """)] if has_six_phase and "adaptive_session" in outcome else []),
        markdown("""
            ## Credits and provenance

            Kaggle's Santa 2026 competition supplies the puzzle data, calculator rules, and toy
            example used in the verifier. [Competition data and rules](https://www.kaggle.com/competitions/santa-2026/data)

            The compact-basis constructor, joint-hub and shifted-factor engines, and Python
            replay verifier were written in this workspace. We ran goodpjw2008's public
            Triwalk engine as a separate benchmark during development. The Deep Rebuild
            notebook also credits Nagi and xinzex for rebuild ideas used in its own search.
            [Deep Rebuild credits](https://www.kaggle.com/code/goodpjw2008/santa-2026-deep-rebuild-annealing-lb-124-482#credits)
            · [Nagi's GPU D2 Lateral Rebuild](https://www.kaggle.com/code/nagendraadisesha/santa-2026-gpu-d2-lateral-rebuild-lb-125-190)
            · [xinzex's Cross Cone Cascade](https://www.kaggle.com/code/xinzex/santa-2026-cross-cone-cascade-lb-125-061)

            Shifted-factor search uses Jim Sinclair's seven bases for deterministic 64-bit
            Miller–Rabin testing and Richard P. Brent's refinement of John M. Pollard's
            factorization algorithm. [Miller–Rabin bases record](https://miller-rabin.appspot.com/)
            · [Brent's factorization paper](https://maths-people.anu.edu.au/brent/pd/rpb051i.pdf)

            ### Benchmark inputs

            The standalone Dev‑20 reference uses instruction counts and peak register counts
            measured from the 124,484 competition portfolio. The structural experiments start
            from ten actual programs in the 124,483 portfolio. Two are the public replacements
            credited below. The other eight were carried forward from our earlier 124,485
            submission (59829010). The original authors of those eight programs are unverified.

            Georgy Mamarin's public frontier index identifies exact public matches for four of
            those eight inherited programs. These links identify where the same instruction
            sequences appear. [Public frontier index](https://www.kaggle.com/datasets/georgymamarin/santa-2026-two-program-lineages)

            | Programs | Public match |
            |---|---|
            | `scored_0580`, `scored_0939` | [liuyfu's Verified Programs dataset](https://www.kaggle.com/datasets/liuyfu/santa-2026-124547-verified-programs) |
            | `scored_0993` | [deepios's Verified Frontier dataset](https://www.kaggle.com/datasets/deepios/santa-2026-verified-frontier-124849) |
            | `scored_0590` | [Ishan Karnick's Frontier Programs](https://www.kaggle.com/code/ishankarnick/santa-2026-frontier-programs-132-239) |

            ### Public programs used in competition submissions

            Each step below imported one shorter program from a goodpjw2008 Deep Rebuild
            release. The v5 notebook's shifted-factor experiment saved zero instructions on
            its ten-puzzle fixture.

            | Puzzle | Instructions | Kaggle submission | Source and use |
            |---|---:|---|---|
            | `scored_0633` | 153 → 152 | 124,484 (59829795) | goodpjw2008's Deep Rebuild v186, embedded in the structural fixture |
            | `scored_0747` | 137 → 136 | 124,483 (59831773) | goodpjw2008's Deep Rebuild v187, embedded in the structural fixture. Ertuğrul Özer's Open Frontier v20 published an identical program |
            | `scored_0689` | 169 → 168 | 124,482 (59832321) | goodpjw2008's Deep Rebuild v188, used in the full competition submission |

            [goodpjw2008's Deep Rebuild Annealing](https://www.kaggle.com/code/goodpjw2008/santa-2026-deep-rebuild-annealing-lb-124-482)
            · [Ertuğrul Özer's Open Frontier](https://www.kaggle.com/code/ozertuu/santa-2026-open-frontier-lb-124-482)
        """),
        *([markdown("""
            ## The 124,481 portfolio

            The 124,481 checkpoint replaces `scored_0294` in our earlier portfolio.
            Its program uses 138 instructions in place of 139 and computes 67 numeric
            values absent from the earlier program. The other 999 rows come from
            our 124,482 submission. Both public source notebooks published the same
            138-instruction program. We took the row from Deep Rebuild v189.
            [goodpjw2008's Deep Rebuild v189](https://www.kaggle.com/code/goodpjw2008/santa-2026-deep-rebuild-annealing-lb-124-481)
            · [Ertuğrul Özer's Open Frontier v22](https://www.kaggle.com/code/ozertuu/santa-2026-open-frontier-lb-124-481)
        """)] if score <= 124481 else []),
        *([markdown("""
            ## The 124,480 portfolio

            The 124,480 checkpoint replaces `scored_0606` in our 124,481 submission.
            The replacement uses 146 instructions in place of 147, computes 34 numeric
            values absent from our earlier program, and peaks at 46 live registers.
            The two public releases publish the identical 146-instruction program.
            We took this row from Deep Rebuild v190.
            [goodpjw2008's Deep Rebuild v190](https://www.kaggle.com/code/goodpjw2008/santa-2026-deep-rebuild-annealing-lb-124-480)
            · [Ertuğrul Özer's Open Frontier v23](https://www.kaggle.com/code/ozertuu/santa-2026-open-frontier-lb-124-480)
        """)] if score <= 124480 else []),
        *([markdown("""
            ## The 124,479 portfolio

            The 124,479 checkpoint replaces `scored_0120` in our 124,480 submission.
            Bonoron (minoriendou) published the 173-instruction replacement for the
            earlier 174-instruction program by liuyfu, using Ishan Karnick's public frontier
            as the starting portfolio. The new program computes 33 values absent from
            our earlier row and reaches 48 live registers. We imported the row from
            Bonoron's notebook output and confirmed an identical row in Open Frontier v24.
            [Bonoron's six-target rebuild](https://www.kaggle.com/code/minoriendou/santa-2026-124-479-six-targets-one-step-saved)
            · [Ishan Karnick's starting portfolio](https://www.kaggle.com/datasets/ishankarnick/santa-2026-frontier-programs/versions/1649)
            · [Ertuğrul Özer's Open Frontier v24](https://www.kaggle.com/code/ozertuu/santa-2026-open-frontier-lb-124-479)
        """)] if score <= 124479 else []),
        markdown(f"""
            ## Inputs and controls

            The official competition input supplies `puzzles.csv`. `DEV20_IDS` below fixes the 20
            scored puzzle IDs and report order. They have 615 targets in total. Treat the results
            as measurements of this development sample.

            Each native process receives one puzzle’s starting values, targets, value limit, register
            count, and seed. It sorts the targets before planning. The comparison cell embeds only
            instruction counts and peak live-register counts from the verified reference.
            It reads the candidate artifact after the constructor has finished.

            | Reproducibility setting | Value |
            |---|---|
            | Runtime | Private Kaggle CPU notebook, internet disabled |
            | Compiler | `g++ -O3 -std=c++17`, with unsigned 128-bit products for overflow checks |
            | Seed and workers | 42, two workers |
            | Search budget | 23-second internal cutoff, 30-second process cap per puzzle |
            | Calculator constraints | 48 registers, positive values within the puzzle’s limit, exact division |

            Input fixture SHA‑256 `{data_sha}`

            Embedded C++ source SHA‑256 `{source_sha}`
        """),
        markdown("""
            ## Constructor

            1. **Build a shared basis.** Start from the puzzle’s seed values and construct up to
               38 basis values. Rank additions by the useful quotient, remainder, and digit
               values they unlock across targets.
            2. **Generate and select target plans.** Try signed quotient–remainder decompositions
               using arithmetic catalogs of reachable values. Some configurations allow completed
               targets to serve as anchors. Select plans jointly by charging for newly required
               values and rewarding reuse across remaining targets.
            3. **Schedule and replay.** Remove computations outside target dependencies, order the
               graph, and allocate registers. The allocator may overwrite an operand on its last read.
               The Python reference then replays the emitted program using exact integers.

            Radix, basis size, and catalog expansion vary within the same constructor. At the
            search cutoff, the engine returns its best complete, register-feasible plan for that
            puzzle. The report records how many configurations ran. A failed replay or process
            timeout stops the benchmark.
        """),
        markdown("""
            ## Benchmark and reference verifier

            The Python reference checks each instruction, every required target, and the instruction
            and serialized byte limits. It measures peak live registers by tracking values through
            their final reads. The audit includes the official toy puzzle, five deliberate replay
            failures, and a check that permuting the target list leaves the fixed-seed quick-mode
            program identical.
        """),
        code(python),
        code(
            "RUN_SCORE_VALIDATION = True\n"
            "RUN_COMPACT_REFERENCE = False\n"
            "RUN_JOINT_HUBS = False\n"
            "RUN_SHIFTED_FACTORS = False\n"
            "WORK = Path('/kaggle/working')\n"
            "paths = (Path('/kaggle/input/competitions/santa-2026/puzzles.csv'),\n"
            "         Path('/kaggle/input/santa-2026/puzzles.csv'))\n"
            "data_path = next((path for path in paths if path.is_file()), None)\n"
            "if data_path is None:\n"
            "    raise FileNotFoundError('Attach the official Santa 2026 competition input')\n"
        ),
        markdown(f"""
            ## Export for Kaggle scoring

            The frozen 1,000-program portfolio has **{score:,} instructions**. The next two cells
            hold the compressed CSV and its verifier. The verifier checks the official puzzle
            IDs, replays every program, and checks the instruction count and file checksum.
            A successful run writes `/kaggle/working/submission.csv` for competition scoring.
            See Credits and provenance for the portfolio's sources.

            Submission CSV SHA-256 `{submission_sha}`
        """),
        payload,
        code(verifier),
        code(dedent(f"""
            if RUN_SCORE_VALIDATION:
                import base64
                import gzip
                import hashlib
                from tempfile import TemporaryDirectory

                contents = gzip.decompress(base64.b64decode(PORTFOLIO_BASE64, validate=True))
                if hashlib.sha256(contents).hexdigest() != {submission_sha!r}:
                    raise ValueError('Submission CSV checksum failed')
                total = verify_portfolio(data_path, contents, {score})
                destination = WORK / 'submission.csv'
                with TemporaryDirectory(dir=WORK) as staging:
                    candidate = Path(staging) / destination.name
                    candidate.write_bytes(contents)
                    candidate.replace(destination)
                print(f'Replayed 1,000 puzzle programs. {{total:,}} instructions. Wrote {{destination}}.')
        """).lstrip()),
        *(strategy_cells(folder, outcome, source, reference) if outcome is not None else []),
        markdown("""
            ## Compile and audit

            Run the cells in order on Kaggle. This cell checks the mounted competition data,
            compiles the embedded C++ source, prints the basis, decomposition, and allocation logic,
            and runs the audit before benchmarking.
        """),
        compact_reference_cell(
            "\n".join([
                "WORK = Path('/kaggle/working')",
                "paths = (Path('/kaggle/input/competitions/santa-2026/puzzles.csv'),",
                "         Path('/kaggle/input/santa-2026/puzzles.csv'))",
                "data_path = next((path for path in paths if path.is_file()), None)",
                "if data_path is None:",
                "    raise FileNotFoundError('Attach the official Santa 2026 competition input')",
                "puzzles = read_puzzles(data_path)",
                "source = WORK / 'compact_basis.cpp'",
                "executable = WORK / 'compact_basis'",
                "source.write_text(" + repr(source) + ", encoding='utf-8')",
                "compile_engine(source, executable)",
                "audit(executable, puzzles, source)",
            ])
        ),
        markdown("""
            ## Run the standalone test

            The runner saves all 20 replay-verified programs to `dev20_programs.json` in
            `/kaggle/working`. Each record includes instruction count, basis size, peak live
            registers, spills, elapsed time, and completed search configurations.
        """),
        compact_reference_cell("raw_path = WORK / 'dev20_programs.json'\n"
                               "results = run_dev20(executable, puzzles, raw_path, workers=2)\n"),
        markdown("""
            ## Compare with the reference

            `dev20_report.md` records the standalone total, the verified reference, and the hypothetical
            sum of the shorter program for each puzzle. Interpret the per-puzzle minimum as a
            diagnostic for the fixed Dev‑20 slice. The outputs are Dev‑20 test artifacts.
        """),
        compact_reference_cell(
            "from IPython.display import Markdown, display\n"
            "with raw_path.open(encoding='utf-8') as handle:\n"
            "    results = json.load(handle)\n"
            "assert [row['id'] for row in results] == list(DEV20_IDS)\n"
            "reference = " + repr(reference) + "\n"
            "display(Markdown(comparison(results, reference, WORK / 'dev20_report.md')))\n"
        ),
        markdown("""
            ## Joint-hub structural experiment

            The scored reference portfolio is 124,483 instructions. On puzzle scored_0747,
            goodpjw2008’s public rebuild replaces 49 represented values with 48 new values,
            reducing the program from 137 to 136 instructions. Kaggle scored the merged
            1,000-puzzle CSV at 124,483 under submission 59831773. See Credits and provenance
            for the source of each program.

            The new experiment tests a separate hypothesis on ten fixed puzzles. It withholds a
            group of targets, retains the provenance needed by the remaining targets, and seeks
            a new hub shared by two or more withheld targets. Exact quotient–remainder matches
            and continued-fraction estimates propose hubs. Replay checks every resulting full
            program. An accepted replacement must save instructions and introduce at least
            12 new values.

            In the larger local sweep, 3,427 searches generated 6,980 bundles and selected 187
            across 181 puzzles. The sweep found zero improving whole-program replacements.
            These figures describe the larger sweep. The report below measures the fixed
            ten-puzzle notebook run separately.

            The private fixture contains the ten reference programs from the 124,483 portfolio.
            The run uses two CPU workers, 12 trials per puzzle, and a 180-second process cap.
            Outputs are hub_trial_report.md and hub_trial_improvements.json in /kaggle/working.
            The ten-puzzle result is a pilot measurement.
        """),
        markdown(f"""
            ## Shifted-factor forest and joint block selection

            The candidate generator factors **target ± residual** before choosing a retained
            computation. It groups exact products that share a factor across multiple targets.
            Deterministic primality tests and bounded Pollard–Brent splitting keep the library
            reproducible. An unresolved composite can appear as an exact factor, and the
            report records which shifted values were fully factored. Factoring target sums and
            differences also reveals common signed residuals absent from the reference programs.

            For each large cut, the constructor prices the union of complete target plans
            against the same retained graph. A shared factor or residual is charged once
            even when several outputs depend on it. It compares candidate blocks, schedules
            the resulting programs, and replays every accepted replacement. Set
            `RUN_SHIFTED_FACTORS` to enable this experiment.

            The wider 179-puzzle factor-generation pilot examined 395,081 shifted products and
            discovered 25,590 candidate bundles. Greedy selection found zero savings on that
            sweep. This notebook tests the joint selector separately on the fixed ten-puzzle
            fixture. It writes `factor_trial_report.md` and `factor_trial_improvements.json`.

            The public replacement for scored_0689 constructs 68 new values. See Credits and
            provenance for its source and the scored full portfolio. This experiment uses the
            same frozen ten-puzzle 124,483 fixture as v4.

            Embedded structural engine SHA‑256 {hub_source_sha}

            Ten-puzzle anchor fixture SHA‑256 {hub_fixture_sha}
        """),
        code(hub_python),
        code(
            "if RUN_JOINT_HUBS or RUN_SHIFTED_FACTORS:\n"
            "    from IPython.display import Markdown, display\n"
            "    hub_source = WORK / 'joint_hub_regrow.cpp'\n"
            "    hub_executable = WORK / 'joint_hub_regrow'\n"
            "    hub_source.write_text(" + repr(hub_source) + ", encoding='utf-8')\n"
            "    compile_engine(hub_source, hub_executable)\n"
            "    hub_puzzles = read_puzzles(data_path, HUB_IDS)\n"
            "    hub_fixture = " + repr(hub_fixture) + "\n"
            "    if RUN_JOINT_HUBS:\n"
            "        display(Markdown(run_hub_trial(hub_executable, hub_puzzles, hub_fixture, WORK)))\n"
            "    if RUN_SHIFTED_FACTORS:\n"
            "        display(Markdown(run_hub_trial(hub_executable, hub_puzzles, hub_fixture, WORK, factoring=True)))\n"
        ),
        markdown(r"""
            ## Reproduce locally and track versions

            From the workspace root, point the runner at the official puzzle file and the verified
            reference. The runner saves the candidates before reading the reference CSV.

            ```sh
            python3 santa_dev20/benchmark.py /path/to/puzzles.csv ./dev20-run \
              --baseline /path/to/submission_124484.csv --workers 2
            ```

            Compare runs with the same IDs and reference. The completed configuration count may vary
            by machine because the search uses a wall-clock cutoff. Kaggle v2 completed 209 of 240
            configurations. Its slowest puzzle took 23.184 seconds.

            | Kaggle version | Change | Test result |
            |---|---|---|
            | v1 | Initial standalone notebook | `scored_0183` exceeded the 30-second process cap |
            | v2 | Two workers and a reported internal search cutoff | 8,198 ops, 20 of 20 valid, zero spills |
            | v3 | Documented the protocol, inputs, validation, results, and version policy | Code cells match v2 |
            | v4 | Added the joint-hub structural experiment and the scored 124,483 reference | See the joint-hub report |
            | v5 | Added shifted-factor discovery and joint block selection | See the shifted-factor report |
            | v6 | Documented code, benchmark, and submission provenance | Code cells match v5 |
            | v7 | Verify and export the full portfolio for a notebook-linked submission | 1,000 programs and 124,482 instructions verified locally |

            Version 7 received a Kaggle score of 124,482 under submission 59832894.
            Strategy versions 8 through 12 each scored 124,482. Version 13 scored 124,481
            under submission 59834760 with the credited `scored_0294` rebuild.
            Version 14 contains the register-snapshot and MILP pilot.
            Version 15 scored 124,480 under submission 59836521 with the credited
            `scored_0606` rebuild. Version 16 exports the 124,479 checkpoint with
            Bonoron's credited `scored_0120` rebuild.

            Save each new revision to this same [private Kaggle notebook](https://www.kaggle.com/code/moranzavdi/santa-2026-compact-basis-dev20).
            Use its version history to compare prior runs. Record the exact version and measured
            result whenever the solver or its execution settings change.
        """),
        *([markdown("""
            Version 17 added the Bonoron-inspired six-target search and replayed the score portfolio.
            Its search cases reached the process cap. Version 18 uses an exact divisibility test
            with a precomputed inverse per trial factor and assigns separate budgets to the
            eight-case screen and the two-case wide-offset run.
        """)] if has_six_target or has_frontier_levers or has_gpu_helper or has_residual else []),
        *([markdown("""
            Version 19 adopts the credited public frontier rows and adds a reproducible
            value-inventory audit of the changes since 124,479.
        """)] if has_frontier_levers or has_gpu_helper or has_residual else []),
        *([markdown("""
            Version 20 adds the shared-helper GPU search, its exact CPU arithmetic controls,
            and an independently verified full portfolio export.
        """)] if has_gpu_helper or has_residual else []),
        *([markdown("""
            Version 21 compares whole-program restarts and multi-target reconstruction with
            HYPERWALK, starting from three verified programs for the same puzzle.
        """)] if has_residual else []),
        *([markdown("""
            Version 22 adds learned neighborhood selection, population crossover, neural factor
            proposals, a graph feasibility model and online policy updates on `scored_0345`.
        """)] if has_six_phase else []),
        *([markdown("""
            The adaptive session extends version 22 with three exchange temperatures,
            rewards recorded after six accepted changes and a four-mode CPU rerun.
        """)] if has_six_phase and "adaptive_session" in outcome else []),
    ]
    notebook = {"nbformat": 4, "nbformat_minor": 2, "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "file_extension": ".py", "mimetype": "text/x-python"},
    }, "cells": cells}
    (destination / NOTEBOOK_FILE).write_text(json.dumps(notebook, ensure_ascii=False, indent=1) + "\n",
                                             encoding="utf-8")
    metadata = {
        "id": KAGGLE_NOTEBOOK, "id_no": KAGGLE_NOTEBOOK_ID, "title": KAGGLE_TITLE,
        "code_file": NOTEBOOK_FILE, "language": "python", "kernel_type": "notebook",
        "is_private": True, "enable_gpu": bool(has_gpu_helper), "enable_tpu": False, "enable_internet": False,
        "dataset_sources": ["sefacicek46/santa-2026-hyperwalk-programs-127988"] if has_residual else [],
        "competition_sources": ["santa-2026"], "kernel_sources": [],
    }
    metadata_path.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(f"Packaged {KAGGLE_NOTEBOOK} under {destination}")


if __name__ == "__main__":
    main()
