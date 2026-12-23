"""Train and evaluate the standalone arithmetic strategy experiments."""

import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
from math import gcd
from pathlib import Path
import json
import os

import numpy as np

from benchmark import DEV20_IDS, compile_engine, measured_baseline, read_puzzles
from strategy_common import evaluate_strategy, strategy_summary


BASE_PROFILE = [128, 0, 0, 24, 0.65, 0, 0, 0.12, 0, 0.72]
FAMILY_PROFILES = {
    "independent": [625, 0, 1, 34, 0.65, 0.12, 0, 0.12, 0, 0.72],
    "mixed": [125, 0, 1, 32, 0.68, 0.12, 0.11, 0.11, 0, 0.78],
    "shared": [36, 0, 1, 27, 0.80, 0.10, 0.18, 0.17, 0, 0.81],
    "multiplicative": [216, 0, 1, 28, 0.55, 0.12, 0.52, 0.09, 0, 0.80],
    "tiny": [3, 0, 0, 15, 0.50, 0, 0.11, 0.05, 0, 0.65],
}
SEED = 20261214


def labelled_practice(path):
    with Path(path).open(newline="", encoding="utf-8-sig") as handle:
        return {r["id"]: (r["family"], r["design_tier"]) for r in csv.DictReader(handle)}


def treatment(profile, **options):
    return {"profile": profile, **options}


def measure(data, engine, keys, profile, workers, **options):
    return evaluate_strategy(data, engine, dict.fromkeys(keys, treatment(profile, **options)),
                             workers=workers)


def aggregate(results):
    return {
        "cases": len(results), "valid": sum("ops" in row for row in results),
        "ops": sum(row.get("ops", 0) for row in results),
        "peak_48": sum(row.get("peak_live", 0) == 48 for row in results),
    }


def objective(rows):
    return sum(row.get("ops", 8_000) for row in rows)


def mapped_profile(vector):
    x = np.clip(vector, 0, 1)
    return [round(2 ** (4 + x[0] * 8)), 0, int(x[1] >= 0.34), round(19 + 19*x[2]),
            round(0.25 + x[3], 4), round(0.8*x[4], 4), round(1.35*(x[5] - 0.45), 4),
            round(0.025 + 0.135*x[6], 4), round(0.45*x[7], 4), round(0.25 + x[8], 4)]


def tune_codebook(args, engine):
    rng = np.random.default_rng(SEED)
    labels = labelled_practice(args.practice)
    train = [key for key,(family,tier) in labels.items() if family == "independent" and tier == "hard"]
    rng.shuffle(train)
    train, holdout = train[:args.train_cases], train[args.train_cases:args.train_cases+8]
    if len(holdout) != 8:
        raise ValueError("need eight separate practice holdout puzzles")
    dim, population, mu = 9, 8, 4
    weights = np.log(mu + 0.5) - np.log(np.arange(1, mu+1))
    weights /= weights.sum()
    effective = 1 / np.square(weights).sum()
    cc = (4 + effective/dim)/(dim + 4 + 2*effective/dim)
    cs = (effective + 2)/(dim + effective + 5)
    c1 = 2/((dim + 1.3)**2 + effective)
    cmu = min(1 - c1, 2*(effective - 2 + 1/effective)/((dim + 2)**2 + effective))
    damping = 1 + 2*max(0, np.sqrt((effective - 1)/(dim + 1)) - 1) + cs
    norm = np.sqrt(dim)*(1 - 1/(4*dim) + 1/(21*dim*dim))
    covariance = np.eye(dim)
    pc = np.zeros(dim)
    ps = np.zeros(dim)
    center = np.array([0.60, 0.61, 0.72, 0.38, 0.17, 0.47, 0.62, 0.12, 0.47])
    sigma = 0.24
    trace = []
    best = None
    for generation in range(args.generations):
        eigen, axes = np.linalg.eigh(covariance)
        scales = np.sqrt(np.maximum(1e-12, eigen))
        candidates = rng.normal(size=(population, dim)) @ (axes * scales).T
        scores = []
        for point in candidates:
            profile = mapped_profile(center + sigma * point)
            rows = measure(args.practice, engine, train, profile, args.workers)
            scores.append((objective(rows), profile))
        indices = sorted(range(population), key=lambda i: scores[i][0])[:mu]
        winner = scores[indices[0]]
        if best is None or winner[0] < best[0]:
            best = winner
        trace.append({"generation": generation + 1, "best": winner[0], "profile": winner[1]})
        print(f"CMA-ES generation {generation + 1}: {winner}", flush=True)
        strong = candidates[indices]
        shift = weights @ strong
        center += sigma * shift
        ps = (1-cs)*ps + np.sqrt(cs*(2-cs)*effective) * (axes @ ((axes.T @ shift)/scales))
        h = np.linalg.norm(ps)/np.sqrt(1-(1-cs)**(2*(generation+1))) < norm*(1.4+2/(dim+1))
        pc = (1-cc)*pc + h*np.sqrt(cc*(2-cc)*effective)*shift
        covariance = ((1-c1-cmu)*covariance + c1*(np.outer(pc,pc) + (not h)*cc*(2-cc)*covariance)
                      + cmu * ((strong * weights[:,None]).T @ strong))
        sigma *= np.exp(cs/damping * (np.linalg.norm(ps)/norm - 1))
    profile = best[1]
    configurations = dict.fromkeys(DEV20_IDS, treatment(profile))
    metrics = {
        "profile": profile, "generations": trace, "practice_tune_ids": train,
        "practice_holdout_ids": holdout,
        "practice_control": aggregate(measure(args.practice, engine, holdout, BASE_PROFILE, args.workers)),
        "practice_tuned": aggregate(measure(args.practice, engine, holdout, profile, args.workers)),
        "dev20_quick_control": aggregate(measure(args.puzzles, engine, DEV20_IDS, BASE_PROFILE, args.workers)),
    }
    return configurations, metrics


def features(puzzle):
    starts = puzzle.starts
    targets = sorted(puzzle.targets)
    logs = np.log2(targets)
    pairs = [(a,b) for i,a in enumerate(targets) for b in targets[:i]]
    divides = [gcd(a,b).bit_length() for a,b in pairs]
    close = [abs(a-b)/max(a,b) for a,b in pairs]
    squares = {int(t ** 0.5) for t in targets}
    smooth = []
    for value in targets:
        before = value
        for p in (2,3,5,7,11,13,17,19,23,29,31):
            while value % p == 0:
                value //= p
        smooth.append((before.bit_length()-value.bit_length())/max(1,before.bit_length()))
    return np.array([
        len(starts), len(targets), np.mean(np.log2(starts)), max(starts).bit_length(),
        np.mean(logs), np.std(logs), logs[-1]-logs[0], puzzle.limit.bit_length(),
        np.mean(np.array(close)<0.01) if close else 0,
        np.mean(np.array(close)<0.00001) if close else 0,
        np.mean(divides) if divides else 0,
        np.mean(np.array(divides)>=8) if divides else 0,
        np.mean(smooth), len(squares)/len(targets),
    ])


@dataclass
class Split:
    feature: int
    cutoff: float
    low: object
    high: object


def fit_forest(x, y, rng, n_labels, trees=51):
    def fit(indices, depth):
        counts = np.bincount(y[indices], minlength=n_labels)
        if depth >= 6 or len(indices) < 7 or counts.max() == len(indices):
            return int(counts.argmax())
        best_loss = len(indices)
        best = None
        for column in rng.choice(x.shape[1], 4, replace=False):
            feature = x[indices, column]
            for cutoff in np.quantile(feature, [0.2,0.35,0.5,0.65,0.8]):
                lows = feature <= cutoff
                a, b = indices[lows], indices[~lows]
                if len(a) < 3 or len(b) < 3:
                    continue
                lc, rc = (np.bincount(y[group], minlength=n_labels) for group in (a,b))
                loss = len(indices) - np.square(lc).sum()/len(a) - np.square(rc).sum()/len(b)
                if loss < best_loss:
                    best_loss, best = loss, (int(column), float(cutoff), a, b)
        if best is None:
            return int(counts.argmax())
        column, cutoff, a, b = best
        return Split(column, cutoff, fit(a, depth+1), fit(b, depth+1))

    return [fit(rng.integers(0, len(y), len(y)), 0) for _ in range(trees)]


def predict_forest(forest, row):
    votes = Counter()
    for node in forest:
        while isinstance(node, Split):
            node = node.low if row[node.feature] <= node.cutoff else node.high
        votes[node] += 1
    return votes.most_common(1)[0][0]


def family_routing(args, engine):
    labels = labelled_practice(args.practice)
    practice = read_puzzles(args.practice, labels)
    rng = np.random.default_rng(SEED)
    groups = defaultdict(list)
    for key,(family,_) in labels.items():
        groups[family].append(key)
    families = sorted(groups)
    train, holdout = [], []
    tuned = json.loads(args.prior.read_text())["metrics"]["profile"]
    profiles = {}
    specialist_probes = {}
    for family, ids in sorted(groups.items()):
        rng.shuffle(ids)
        n = max(1, round(len(ids)*0.25))
        train.extend(ids[n:])
        holdout.extend(ids[:n])
        candidates = [tuned, FAMILY_PROFILES[family]]
        probe = ids[n:n+min(6, len(ids)-n)]
        scores = [objective(measure(args.practice, engine, probe, profile, args.workers))
                  for profile in candidates]
        profiles[family] = candidates[int(np.argmin(scores))]
        specialist_probes[family] = {"ids": probe, "scores": scores}

    def train_model(keys):
        x = np.array([features(practice[key]) for key in keys])
        y = np.array([families.index(labels[key][0]) for key in keys])
        return fit_forest(x, y, rng, len(families))

    forest = train_model(train)
    holdout_predictions = {k: families[predict_forest(forest, features(practice[k]))] for k in holdout}
    forest = train_model(list(labels))
    scored = read_puzzles(args.puzzles, [f"scored_{i:04}" for i in range(1,1001)])
    predictions = {k: families[predict_forest(forest, features(puzzle))] for k,puzzle in scored.items()}
    configurations = {key: treatment(profiles[predictions[key]]) for key in DEV20_IDS}
    by_family = {family: [key for key in predictions if predictions[key] == family and key not in configurations][:3]
                 for family in families}
    for family, keys in by_family.items():
        configurations.update(dict.fromkeys(keys, treatment(profiles[family])))
    confusion = {family: dict(Counter(holdout_predictions[k] for k in holdout if labels[k][0] == family))
                 for family in families}
    metrics = {
        "profile": tuned, "practice_train_count": len(train), "practice_holdout_count": len(holdout),
        "holdout_correct": sum(holdout_predictions[k] == labels[k][0] for k in holdout),
        "holdout_majority": max(Counter(labels[k][0] for k in holdout).values()),
        "confusion": confusion, "scored_routing_counts": dict(Counter(predictions.values())),
        "scored_routing": predictions, "specialists": profiles, "specialist_probes": specialist_probes,
    }
    return configurations, metrics


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stage", choices=("codebook", "routing"))
    cli.add_argument("--puzzles", type=Path, required=True)
    cli.add_argument("--practice", type=Path, required=True)
    cli.add_argument("--baseline", type=Path, required=True)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--prior", type=Path)
    cli.add_argument("--generations", type=int, default=3)
    cli.add_argument("--train-cases", type=int, default=10)
    cli.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 1))
    args = cli.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    engine = args.out / "compact_basis"
    compile_engine(Path(__file__).with_name("compact_basis.cpp"), engine)
    stage = tune_codebook if args.stage == "codebook" else family_routing
    configurations, metrics = stage(args, engine)
    rows = evaluate_strategy(args.puzzles, engine, configurations, workers=args.workers)
    reference = measured_baseline(args.baseline, read_puzzles(args.puzzles))
    summary = strategy_summary(rows, reference)
    outcome = {"strategy": args.stage, "configurations": configurations,
               "metrics": metrics, "summary": summary, "results": rows}
    (args.out / "outcome.json").write_text(json.dumps(outcome, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(summary), flush=True)


if __name__ == "__main__":
    main()
