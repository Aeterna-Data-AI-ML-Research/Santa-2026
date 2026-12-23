"""Evaluate the learned constructor and retrain it on verified improving rollouts."""

import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np

from benchmark import DEV20_IDS, compile_engine, measured_baseline, read_puzzles
from strategy_common import evaluate_strategy, strategy_summary
from strategy_experiments import aggregate, labelled_practice, objective, treatment
from value_training import load_model, program_examples, save_model, train


def config(keys, profile, strength=0.0, branches=1, seed=42):
    options = {"seed":seed}
    if strength:
        options["learned"] = [strength,branches]
    return dict.fromkeys(keys,treatment(profile,**options))


def practice_groups(path, reserved):
    labels = labelled_practice(path)
    independent = [key for key,(family,_) in labels.items() if family=="independent" and key not in reserved]
    mixed = [key for key,(family,_) in labels.items() if family=="mixed" and key not in reserved]
    return independent,mixed


def batches(puzzles, programs, pressure):
    xs,ys,weights = [],[],[]
    for row in programs:
        if "program" not in row:
            continue
        puzzle = puzzles[row["id"]]
        x,y = program_examples(puzzle,row["program"],pressure)
        bits = sum(t.bit_length() for t in puzzle.targets)
        xs.append(x)
        ys.append(y)
        weights.append(np.full(len(y),np.clip(bits/max(1,row["ops"])/5,0.4,2),dtype=np.float32))
    if not xs:
        return np.empty((0,10),dtype=np.float32), np.empty(0,dtype=np.float32), np.empty(0,dtype=np.float32)
    return np.concatenate(xs),np.concatenate(ys),np.concatenate(weights)


def update(args, previous, programs, practice, name, pressure):
    x,y,weights = batches(practice,programs,pressure)
    if not len(y):
        return previous,0
    with np.load(args.synthetic/"synthetic.npz") as data:
        train_idx = np.flatnonzero(~data["heldout"])
        rng = np.random.default_rng(28+len(y))
        idx = rng.choice(train_idx,min(20_000,max(3500,2*len(y))),replace=False)
        mixed_x = np.concatenate((data["x"][idx],x))
        mixed_y = np.concatenate((data["y"][idx],y))
    emphasis = np.concatenate((np.ones(len(idx),dtype=np.float32),3*weights))
    model = train(mixed_x,mixed_y,20261214,3,emphasis,load_model(previous))
    output = args.out/f"{name}.txt"
    save_model(output,model)
    return output,len(y)


def learned(args, engine, profile):
    excluded = set(args.tuning["practice_tune_ids"]+args.tuning["practice_holdout_ids"])
    practice = read_puzzles(args.practice,labelled_practice(args.practice))
    independent,mixed = practice_groups(args.practice,excluded)
    seeds = independent[:12]+mixed[:12]
    teacher = evaluate_strategy(args.practice,engine,config(seeds,profile),workers=args.workers)
    model,n = update(args,args.synthetic/"value_model.txt",teacher,practice,"practice_augmented",0)
    selection = independent[12:17]+mixed[12:17]
    strengths = [0.45,1.65,3.25]
    scores = []
    for strength in strengths:
        rows = evaluate_strategy(args.practice,engine,config(selection,profile,strength,2),
                                 model,workers=args.workers)
        scores.append({"strength":strength,"objective":objective(rows),"summary":aggregate(rows)})
    strength = min(scores,key=lambda row:row["objective"])["strength"]
    configurations = config(DEV20_IDS,profile,strength,3)
    metrics = {
        **json.loads((args.synthetic/"training.json").read_text()),
        "profile":profile, "strength":strength, "branches":3, "practice_suffix_states":n,
        "practice_teacher":aggregate(teacher), "practice_strength_tuning":scores,
        "practice_training_ids":seeds, "practice_selection_ids":selection,
    }
    return configurations,metrics,model,teacher


def expert(args, engine, profile):
    previous = json.loads(args.prior.read_text())
    start_model = args.out/"prior_model.txt"
    start_model.write_text(previous["model"],encoding="utf-8")
    strength = previous["metrics"]["strength"]
    reserved = set(args.tuning["practice_holdout_ids"]+previous["metrics"]["practice_selection_ids"])
    independent,mixed = practice_groups(args.practice,reserved)
    train_keys = independent[:14]+mixed[:14]
    holdout = args.tuning["practice_holdout_ids"]+mixed[14:20]
    practice = read_puzzles(args.practice,train_keys)
    current_model = start_model
    initial = evaluate_strategy(args.practice,engine,config(train_keys,profile,strength,2),
                                current_model,workers=args.workers)
    incumbents = {row["id"]:row for row in initial if "ops" in row}
    trace = []
    reference = measured_baseline(args.baseline,read_puzzles(args.puzzles))
    for iteration in range(2):
        trial_results = []
        for arm, penalty in enumerate((0.0,0.35,0.75)):
            proposal = profile.copy()
            proposal[8] = penalty
            proposal[2] = 1 if arm == 2 else profile[2]
            trial_results.extend(evaluate_strategy(
                args.practice,engine,config(train_keys,proposal,strength,2,83+iteration*211+arm*13),
                current_model,workers=args.workers))
        accepted = {}
        filled = 0
        for row in sorted((r for r in trial_results if "ops" in r),
                          key=lambda r:(r["ops"],r["peak_live"])):
            key = row["id"]
            baseline = incumbents.get(key)
            if baseline is None:
                incumbents[key] = row
                filled += 1
            elif row["ops"] < baseline["ops"]:
                accepted[key] = incumbents[key] = row
        current_model,n = update(args,current_model,accepted.values(),practice,f"round_{iteration+1}",0.45)
        proposed = profile.copy()
        proposed[8] = 0.35
        check = evaluate_strategy(args.practice,engine,config(holdout,proposed,strength,2),
                                  current_model,workers=args.workers)
        dev = evaluate_strategy(args.puzzles,engine,config(DEV20_IDS,proposed,strength,3),
                                current_model,workers=args.workers)
        trace.append({"round":iteration+1, "training_rollouts":len(trial_results),
                      "valid_rollouts":sum("ops" in row for row in trial_results),
                      "strictly_shorter_training_programs":len(accepted), "newly_solved":filled,
                      "suffix_states":n, "practice_holdout":aggregate(check),
                      "dev20":strategy_summary(dev,reference)})
        print(json.dumps(trace[-1]),flush=True)
    configurations = config(DEV20_IDS,proposed,strength,3)
    return configurations,{"profile":proposed, "strength":strength,"branches":3,
                           "practice_training_ids":train_keys,"practice_holdout_ids":holdout,
                           "initial_practice":aggregate(initial),"rounds":trace},current_model,list(incumbents.values())


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("strategy",choices=("value","expert"))
    for name in ("puzzles","practice","baseline","out","synthetic","codebook"):
        cli.add_argument("--"+name,type=Path,required=True)
    cli.add_argument("--prior",type=Path)
    cli.add_argument("--workers",type=int,default=7)
    args = cli.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    args.tuning = json.loads(args.codebook.read_text())["metrics"]
    engine = args.out/"compact_basis"
    compile_engine(Path(__file__).with_name("compact_basis.cpp"),engine)
    experiment = learned if args.strategy=="value" else expert
    configurations,metrics,model,practice_programs = experiment(args,engine,args.tuning["profile"])
    rows = evaluate_strategy(args.puzzles,engine,configurations,model,workers=args.workers)
    reference = measured_baseline(args.baseline,read_puzzles(args.puzzles))
    summary = strategy_summary(rows,reference)
    data = {"strategy":args.strategy,"configurations":configurations,"metrics":metrics,
            "summary":summary,"model":model.read_text(),"results":rows,
            "practice_programs":practice_programs}
    (args.out/"outcome.json").write_text(json.dumps(data,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(summary),flush=True)


if __name__ == "__main__":
    main()
