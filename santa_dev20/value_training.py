"""Generate legal register trajectories and train the compact C++ value model."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from benchmark import ElfVM, Puzzle


PRIMES = (2, 3, 5, 7, 11, 13)


def magnitude(values):
    return np.frexp(values.astype(np.float64))[1]


def target_features(values, targets, count, limits):
    valid = targets > 0
    scale = np.maximum(1, np.minimum(8, count))
    residues = targets % values[:, None]
    distances = np.abs(magnitude(targets) - magnitude(values)[:, None])
    residual = (magnitude(np.minimum(residues, values[:, None] - residues))*valid).sum(axis=1)
    nearby = ((distances <= 8)*valid).sum(axis=1)
    gaps = (distances*valid).sum(axis=1)
    return residual/(scale*limits), nearby/scale, gaps/(scale*limits)


def simulate(practice, trajectories, seed):
    rng = np.random.default_rng(seed)
    with practice.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    ids = rng.integers(0, len(rows), trajectories)
    counts = np.array([len(json.loads(rows[i]["starting_values"])) for i in ids])
    limits = np.array([int(rows[i]["value_limit"]) for i in ids], dtype=np.int64)
    target_counts = np.array([len(json.loads(rows[i]["targets"])) for i in ids])
    lengths = rng.integers(30, 261, trajectories)
    scale = magnitude(limits)
    regs = np.zeros((trajectories, 48), dtype=np.int64)
    for j, i in enumerate(ids):
        regs[j, :counts[j]] = json.loads(rows[i]["starting_values"])
    starts = regs.copy()
    size = int(max(lengths))
    outputs = np.empty((size, trajectories), dtype=np.int64)
    traces = np.empty((size, trajectories, 4), dtype=np.int16)
    fields = np.zeros((size, trajectories, 10), dtype=np.float32)
    index = np.arange(trajectories)
    for step in range(size):
        heads = np.minimum(48, counts + step)
        a_idx = rng.integers(0, heads)
        b_idx = rng.integers(0, heads)
        a, b = regs[index, a_idx], regs[index, b_idx]
        hi, lo = np.maximum(a,b), np.minimum(a,b)
        # Record both sampled arithmetic and legal fallback choices.
        add = (hi <= limits - lo)
        multiply = hi <= limits // lo
        difference = hi != lo
        divide = hi % lo == 0
        requested = rng.choice(4, size=trajectories, p=[0.34,0.36,0.16,0.14])
        legal = np.choose(requested, [add, multiply, difference, divide])
        fallback = np.where(difference, 2, np.where(add, 0, 4))
        op = np.where(legal, requested, fallback)
        value = np.choose(op, [hi + lo, np.where(multiply, hi, 1)*lo, hi-lo, hi//lo, np.ones_like(hi)])
        left = np.where(a >= b, a_idx, b_idx)
        right = np.where(op == 4, left, np.where(a >= b, b_idx, a_idx))
        dest = np.where(heads < 48, heads, rng.integers(0,48,trajectories))
        outputs[step] = value
        traces[step] = np.stack((op,left,right,dest), axis=1)
        fields[step,:,0] = magnitude(value)/scale
        fields[step,:,1] = magnitude(hi)/scale
        fields[step,:,2] = np.where(op==4,magnitude(hi),magnitude(lo))/scale
        fields[step,:,6] = sum(value%p==0 for p in PRIMES)/len(PRIMES)
        divisibility = (regs > 0) & ((regs%value[:,None]==0) |
                                    (value[:,None]%np.maximum(regs,1)==0))
        fields[step,:,7] = divisibility.sum(axis=1)/heads
        fields[step,:,8] = heads/48
        regs[index,dest] = value

    max_targets = max(target_counts)
    unique_targets = np.zeros((trajectories,max_targets), dtype=np.int64)
    first = np.full((trajectories,max_targets), -1, dtype=int)
    for trajectory in range(trajectories):
        length = lengths[trajectory]
        positions = rng.choice(length-1, size=min(target_counts[trajectory]-1,length-1), replace=False)
        goals = np.unique(outputs[np.append(positions,length-1),trajectory])
        sequence = outputs[:length,trajectory]
        original = tuple(int(v) for v in starts[trajectory,:counts[trajectory]])
        unique_targets[trajectory,:len(goals)] = goals
        for j,t in enumerate(goals):
            if t not in original:
                first[trajectory,j] = int(np.flatnonzero(sequence==t)[0])
        if trajectory < 64:
            ops = "+*-//"
            program = [[ops[op], int(a), int(b), int(d)] for op,a,b,d in traces[:length,trajectory]]
            ElfVM.verify(Puzzle(str(trajectory), original, tuple(map(int,goals)), int(limits[trajectory]), 48),
                         program)
    step_labels = lengths[None,:] - np.arange(size)[:, None] - 1
    for step in range(size):
        pending = first >= step
        remaining = pending.sum(axis=1)
        by_rank = np.sort(np.where(pending, unique_targets, np.iinfo(np.int64).max),axis=1)
        indices = np.arange(8)[None,:]*remaining[:,None]//np.maximum(1,np.minimum(8,remaining))[:,None]
        mask = np.arange(8)[None,:] < np.minimum(8,remaining)[:,None]
        targets = np.where(mask,np.take_along_axis(by_rank, np.minimum(indices,max_targets-1),axis=1),0)
        residual, nearby, gaps = target_features(outputs[step],targets,remaining,scale)
        fields[step,:,3], fields[step,:,4], fields[step,:,5] = residual,nearby,gaps
        fields[step,:,9] = remaining/48
    active = (step_labels >= 0) & (fields[:,:,9] > 0)
    valid_trajectories = rng.permutation(trajectories)
    heldout = np.zeros(trajectories, dtype=bool)
    heldout[valid_trajectories[:max(1,trajectories//10)]] = True
    return {"x": fields[active], "y": (step_labels[active]/128).astype(np.float32),
            "heldout": np.broadcast_to(heldout, active.shape)[active], "trajectories": trajectories}


def program_examples(puzzle, program, pressure=0.0):
    peak = ElfVM.verify(puzzle, program)
    registers = [*puzzle.starts, *([None]*(puzzle.registers-len(puzzle.starts)))]
    pending = set(puzzle.targets) - set(puzzle.starts)
    scale = puzzle.limit.bit_length()
    xs, ys = [], []
    for i,(op,a,b,dest) in enumerate(program):
        left, right = registers[a], registers[b]
        if op == "+":
            value = left + right
        elif op == "-":
            value = left - right
        elif op == "*":
            value = left * right
        else:
            value = left // right
        if pending:
            ordered = sorted(pending)
            n = min(8,len(ordered))
            sample = [ordered[j*len(ordered)//n] for j in range(n)]
            residual = sum(min(t%value, value-(t%value)).bit_length() for t in sample)/(n*scale)
            gaps = [abs(t.bit_length()-value.bit_length()) for t in sample]
            pool = [v for v in registers if v is not None]
            xs.append([value.bit_length()/scale, left.bit_length()/scale, right.bit_length()/scale,
                       residual, sum(v<=8 for v in gaps)/n, sum(gaps)/(n*scale),
                       sum(value%p==0 for p in PRIMES)/len(PRIMES),
                       sum(v%value==0 or value%v==0 for v in pool)/len(pool),
                       len(pool)/48, len(pending)/48])
            ys.append((len(program)-i-1 + pressure*max(0,peak-40))/128)
        registers[dest] = value
        pending.discard(value)
    return np.array(xs,dtype=np.float32).reshape(-1,10), np.array(ys,dtype=np.float32)


def train(x, y, seed, epochs, weights=None, initial=None):
    rng = np.random.default_rng(seed)
    if initial is None:
        w = rng.normal(0,0.45,(10,16)).astype(np.float32)
        b = np.zeros(16,np.float32)
        out = rng.normal(0,0.12,16).astype(np.float32)
        bias = np.array([y.mean()],dtype=np.float32)
    else:
        w, b, out, bias = [v.copy() for v in initial]
    params = [w,b,out,bias]
    m = [np.zeros_like(p) for p in params]
    v = [np.zeros_like(p) for p in params]
    t = 0
    for epoch in range(epochs):
        order = rng.permutation(len(y))
        for start in range(0,len(y),512):
            ids = order[start:start+512]
            inputs = x[ids]
            hidden = np.maximum(inputs@w+b,0)
            errors = (hidden@out+bias-y[ids])/len(ids)
            if weights is not None:
                errors *= weights[ids]
            gradients = errors[:,None]*out*(hidden>0)
            updates = [inputs.T@gradients, gradients.sum(axis=0), hidden.T@errors,
                       np.array([errors.sum()])]
            t += 1
            for i, update in enumerate(updates):
                m[i] = 0.9*m[i] + 0.1*update
                v[i] = 0.999*v[i] + 0.001*np.square(update)
                params[i] -= 0.004/(1+epoch/3)*m[i]/(1-0.9**t)/(np.sqrt(v[i]/(1-0.999**t))+1e-7)
    return params


def save_model(path, params):
    w,b,out,bias = params
    packed = np.concatenate([w.T.ravel(),b,out,bias])
    np.savetxt(path,packed,fmt="%.9g")


def load_model(path):
    flat = np.loadtxt(path,dtype=np.float32)
    return [flat[:160].reshape(16,10).T,flat[160:176],flat[176:192],flat[192:193]]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("practice",type=Path)
    cli.add_argument("out",type=Path)
    cli.add_argument("--trajectories",type=int,default=6500)
    args = cli.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    data = simulate(args.practice,args.trajectories,20261214)
    print(f"Generated {len(data['y']):,} valid supervised states",flush=True)
    np.savez(args.out/"synthetic.npz",**data)
    x,y,heldout = (data[k] for k in ("x","y","heldout"))
    model = train(x[~heldout],y[~heldout],20261214,5)
    save_model(args.out/"value_model.txt",model)
    w,b,out,bias = model
    predicted = np.maximum(x[heldout]@w+b,0)@out+bias
    stats = {"trajectories": int(data["trajectories"]), "synthetic_states": len(y),
             "train_states": int((~heldout).sum()), "heldout_states": int(heldout.sum()),
             "holdout_mae_ops": float(128*np.abs(predicted-y[heldout]).mean()),
             "constant_mae_ops": float(128*np.abs(y[~heldout].mean()-y[heldout]).mean())}
    (args.out/"training.json").write_text(json.dumps(stats,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(stats),flush=True)


if __name__ == "__main__":
    main()
