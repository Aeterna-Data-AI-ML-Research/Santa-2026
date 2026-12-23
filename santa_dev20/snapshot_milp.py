"""Rebuild whole arithmetic regions with fixed register boundaries and a HiGHS MILP."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
from dataclasses import dataclass
import hashlib
from heapq import heappop, heappush, nsmallest
import json
from pathlib import Path
import random
import subprocess
import warnings

from benchmark import DEV20_IDS, ElfVM, compile_engine, read_puzzles
from portfolio import SCORED_IDS, verify_portfolio


@dataclass
class Snapshot:
    start: int
    end: int
    entry: tuple
    exit: dict
    roots: set
    goals: set
    old: set
    region: set
    reference: dict


def trace(puzzle, program):
    """Capture actual physical registers and produced values after every instruction."""
    regs = list(puzzle.starts) + [None] * (puzzle.registers - len(puzzle.starts))
    states, outputs = [tuple(regs)], []
    for op, i, j, dest in program:
        a, b = regs[i], regs[j]
        if op == "+":
            v = a + b
        elif op == "-":
            v = a - b
        elif op == "*":
            v = a * b
        else:
            v = a // b
        regs[dest] = v
        states.append(tuple(regs))
        outputs.append(v)
    return states, outputs


def suffix_live_registers(program):
    live = set()
    before = [set() for _ in range(len(program) + 1)]
    for i in range(len(program) - 1, -1, -1):
        _, a, b, dest = program[i]
        live.discard(dest)
        live.update((a, b))
        before[i] = live.copy()
    return before


def freeze(puzzle, program, states, outputs, live, start, end):
    entry = states[start]
    roots = {v for v in entry if v is not None}
    exits = {states[end][r]: r for r in sorted(live[end])}
    if len(exits) != len(live[end]):
        return None
    if any(v in roots and entry[r] != v for v, r in exits.items()):
        return None
    outside = set(puzzle.starts) | set(outputs[:start]) | set(outputs[end:])
    goals = (set(puzzle.targets) - outside) | set(exits)
    reference = {}
    for pc in range(start,end):
        op,i,j,_ = program[pc]
        value = outputs[pc]
        if value not in roots:
            reference.setdefault(value,(op,states[pc][i],states[pc][j],value))
    return Snapshot(start, end, entry, exits, roots, goals-roots,
                    set(puzzle.starts) | set(outputs), set(outputs[start:end]), reference)


def windows(program, live, style, count):
    n = len(program)
    if n < 25:
        return []
    ranked = sorted(range(max(1, n//7), max(2, n-26)),
                    key=lambda point: (-len(live[point]), abs(point-n//2), point))
    separated = []
    for point in ranked:
        if all(abs(other - point) >= 15 for other in separated):
            separated.append(point)
        if len(separated) == 6:
            break
    general = [(0,n)]
    general.extend((n*(j+1)//5, n) for j in range(3) if n - n*(j+1)//5 >= 25)
    blocks = [(i, min(n, i+span)) for i in separated for span in (32, 48)
              if min(n, i+span)-i >= 25]
    if style == "whole":
        order = general
    elif style == "blocks":
        order = blocks + general
    else:
        order = [general[0], *blocks[:2], *general[1:], *blocks[2:]]
    return list(dict.fromkeys(order))[:count]


def catalogue(engine, puzzle, snap, donors, width, pool_limit):
    pool = snap.roots | snap.region | snap.goals
    extra = Counter()
    for candidate in donors:
        for node in candidate:
            if node not in pool:
                extra[node] += 1
    if snap.roots != set(puzzle.starts) or snap.region != snap.old-set(puzzle.starts):
        # Prefer donor values around the same magnitudes as the interface or removed region.
        bits = Counter(v.bit_length() for v in snap.region | snap.goals)
        order = sorted(extra, key=lambda v: (-min(3,extra[v]), -bits[v.bit_length()], v))
    else:
        order = sorted(extra, key=lambda v: (-extra[v], v))
    pool.update(order[:pool_limit])
    data = " ".join(map(str, (puzzle.limit, len(pool), len(snap.goals), width,
                              *sorted(pool), *sorted(snap.goals))))
    run = subprocess.run([str(engine)], input=data, text=True, capture_output=True,
                         check=True, timeout=20)
    all_recipes = defaultdict(list)
    for line in run.stdout.splitlines():
        op,a,b,v = line.split()
        a,b,v = int(a),int(b),int(v)
        if v not in snap.roots:
            all_recipes[v].append((op,a,b,v))

    depth = dict.fromkeys(snap.roots,0)
    pending = set(all_recipes)
    frontier = set(snap.roots)
    for level in range(1, snap.end-snap.start+1):
        newly = {v for v in pending if any(a in depth and b in depth and
                 (a in frontier or b in frontier) for _,a,b,_ in all_recipes[v])}
        if not newly:
            break
        depth.update(dict.fromkeys(newly,level))
        pending.difference_update(newly)
        frontier = newly
    kept = {v: [r for r in all_recipes[v] if r[1] in depth and r[2] in depth]
            for v in sorted(depth.keys()-snap.roots)}
    return kept, depth


def orient_catalogue(recipes, depth, snap, recipe_limit):
    """Let new values enter a feasible incumbent order as early as their sources allow."""
    order = dict.fromkeys(snap.roots,-1)
    priorities = {v:i+1 for i,v in enumerate(snap.reference)}
    pending = defaultdict(list)
    wait = []
    ready = []
    queued = set()
    for v, options in recipes.items():
        choices = [snap.reference[v]] if v in snap.reference else options
        for _,a,b,_ in choices:
            missing = {a,b}-snap.roots
            if not missing and v not in queued:
                heappush(ready,(priorities.get(v,0),depth[v],v))
                queued.add(v)
            for parent in missing:
                pending[parent].append((len(wait),v))
            wait.append(len(missing))
    while ready:
        _,_,v = heappop(ready)
        order[v] = len(order)-len(snap.roots)
        for i,out in pending[v]:
            wait[i] -= 1
            if not wait[i] and out not in queued:
                heappush(ready,(priorities.get(out,0),depth[out],out))
                queued.add(out)
    oriented = {}
    for v in order.keys()-snap.roots:
        feasible = [r for r in recipes[v] if all(order.get(a,order[v])<order[v] for a in r[1:3])]
        ranked = sorted(feasible,key=lambda r:(
            r!=snap.reference.get(v),
            max(depth[r[1]],depth[r[2]]),
            depth[r[1]]+depth[r[2]],
            min(r[1],r[2]),max(r[1],r[2]),r[0],
        ))
        distinct = {}
        for r in ranked:
            deps = tuple(sorted(set(r[1:3])))
            distinct.setdefault(deps,r)
        oriented[v] = list(distinct.values())[:recipe_limit]
    return dict(sorted(oriented.items(),key=lambda item: order[item[0]])), order


class RecipeModel:
    def __init__(self, recipes, depth, snap, novel_minimum, enforce_order, require_live=False):
        self.variables = []
        self.by_value = {}
        self.rows = []
        self.lower = []
        self.upper = []
        self.depth = depth
        self.budget = snap.end-snap.start-1
        for v, choices in recipes.items():
            offset = len(self.variables)
            self.variables.extend(choices)
            self.by_value[v] = list(range(offset,len(self.variables)))
        self.binary_count = len(self.variables)
        self.orders = ({v: self.binary_count + i for i,v in enumerate(recipes)}
                       if enforce_order else {})
        self.size = self.binary_count + len(self.orders)
        self.row([(i,1) for i in range(self.binary_count)], upper=self.budget)
        self.row([(i,1) for i,(_,_,_,v) in enumerate(self.variables) if v not in snap.old],
                 lower=novel_minimum)
        consumers = defaultdict(list)
        for v, indices in self.by_value.items():
            self.row([(i,1) for i in indices], lower=int(v in snap.goals), upper=1)
        for i,(_,a,b,v) in enumerate(self.variables):
            for parent in sorted({a,b}-snap.roots):
                consumers[parent].append(i)
                self.row([(i,1), *((j,-1) for j in self.by_value[parent])], upper=0)
                if self.orders:
                    cap = self.budget + 1
                    self.row([(self.orders[v],1),(self.orders[parent],-1),(i,-cap)],
                             lower=1-cap)
        if require_live:
            for v in self.by_value.keys()-snap.goals:
                self.row([*((i,1) for i in self.by_value[v]),
                          *((i,-1) for i in consumers[v])],upper=0)

    def constrain_live_frontiers(self, order, snap, cap, checks):
        """Bound the live-value count at cut points in the chosen instruction order."""
        total = len(order)-len(snap.roots)
        for part in range(1,checks+1):
            point = total*part//(checks+1)
            forced = {v for v in snap.exit if order.get(v,total)<point}
            users = defaultdict(set)
            for i,(_,a,b,v) in enumerate(self.variables):
                if order[v] < point:
                    continue
                for parent in {a,b}-forced:
                    if order[parent]<point:
                        users[parent].add(i)
            terms = []
            for choices in users.values():
                if len(choices)==1:
                    terms.append((next(iter(choices)),1))
                    continue
                live = self.size
                self.size += 1
                for i in sorted(choices):
                    self.row([(live,1),(i,-1)],lower=0)
                terms.append((live,1))
            self.row(terms,upper=cap-len(forced))

    def row(self, values, lower=float("-inf"), upper=float("inf")):
        self.rows.append(values)
        self.lower.append(lower)
        self.upper.append(upper)

    def minimize(self, seconds):
        import numpy as np
        from scipy.optimize import Bounds, LinearConstraint, milp
        from scipy.sparse import coo_matrix

        r, c, data = [], [], []
        for j, row in enumerate(self.rows):
            for i, coef in row:
                r.append(j)
                c.append(i)
                data.append(coef)
        constraints = LinearConstraint(
            coo_matrix((data,(r,c)), shape=(len(self.rows),self.size)).tocsc(),
            np.array(self.lower), np.array(self.upper),
        )
        integrality = np.zeros(self.size,dtype=np.uint8)
        integrality[:self.binary_count] = 1
        lower = np.zeros(self.size)
        upper = np.ones(self.size)
        objective = np.zeros(self.size)
        objective[:self.binary_count] = 1
        for v,i in self.orders.items():
            lower[i] = min(self.budget,self.depth[v])
            upper[i] = self.budget
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore",message="Unrecognized options detected:.*threads")
            result = milp(objective, integrality=integrality, bounds=Bounds(lower,upper),
                          constraints=constraints,
                          options={"threads":1,"time_limit":seconds,"mip_rel_gap":0})
        if result.x is None:
            return result.status, []
        xs = result.x[:self.binary_count]
        if np.max(np.abs(xs-np.round(xs))) > 1e-4:
            return result.status, []
        return result.status, np.flatnonzero(xs > 0.5).tolist()


def unsupported_ids(model, selected, roots):
    pending = list(selected)
    known = set(roots)
    while pending:
        waiting = []
        for i in pending:
            _,a,b,v = model.variables[i]
            if a in known and b in known:
                known.add(v)
            else:
                waiting.append(i)
        if len(waiting) == len(pending):
            return waiting
        pending = waiting
    return []


def emit_snapshot(snapshot, graph, cap, seed, order=None):
    """Allocate within the entry state and preserve physical exit registers for the suffix."""
    sources = Counter()
    users = defaultdict(list)
    need = {}
    for v,(_,a,b,_) in graph.items():
        sources.update((a,b))
        for value in (a,b):
            users[value].append(v)
        need[v] = int(a in graph) + int(b in graph)
    for v in snapshot.exit:
        sources[v] += 1
    mapping = {}
    for index,v in enumerate(snapshot.entry):
        if v is not None and sources[v]:
            mapping.setdefault(v,index)
    for v,r in snapshot.exit.items():
        if v in snapshot.roots:
            mapping[v] = r
    initial_ready = sorted(v for v in graph if not need[v])
    pin_registers = set(snapshot.exit.values())
    rng = random.Random(seed)
    for trial in range(32):
        positions = mapping.copy()
        live_regs = set(positions.values())
        uses = sources.copy()
        waiting = need.copy()
        ready = list(initial_ready)
        program = []
        priorities = {v:rng.random() for v in graph}
        while ready:
            best = None
            for v in ready:
                _,a,b,_ = graph[v]
                ra,rb = positions[a],positions[b]
                drops = set()
                if a==b:
                    if uses[a]==2:
                        drops.add(ra)
                else:
                    if uses[a]==1:
                        drops.add(ra)
                    if uses[b]==1:
                        drops.add(rb)
                available = (set(range(cap))-live_regs) | drops
                dest = snapshot.exit.get(v)
                if dest is not None:
                    if dest not in available:
                        continue
                elif available:
                    ordinary = available-pin_registers
                    dest = min(ordinary or available)
                else:
                    continue
                delta = int(uses[v]>0)-len(drops)
                blocked_pins = len(drops & pin_registers)
                rank = (delta, -blocked_pins, priorities[v]) if trial%2 else (
                    delta+0.5*int(dest in pin_registers and v not in snapshot.exit),
                    -blocked_pins, priorities[v])
                if order is not None and trial==0:
                    rank = (order[v],delta,priorities[v])
                if best is None or rank < best[0]:
                    best = (rank,v,ra,rb,dest,drops)
            if best is None:
                break
            _,v,ra,rb,dest,drops = best
            ready.remove(v)
            op,a,b,_ = graph[v]
            program.append([op,ra,rb,dest])
            uses[a] -= 1
            uses[b] -= 1
            live_regs.difference_update(drops)
            if uses[v]:
                positions[v] = dest
                live_regs.add(dest)
            for dependent in users[v]:
                waiting[dependent] -= 1
                if not waiting[dependent]:
                    ready.append(dependent)
        if len(program) == len(graph):
            return program
    return None


def beam_register_schedule(snapshot, graph, cap, order, width):
    """Search alternate topological orders when the region has no pinned suffix."""
    if snapshot.exit:
        return None
    operations = sorted(graph,key=order.__getitem__) if order is not None else list(graph)
    roots = sorted({a for r in graph.values() for a in r[1:3] if a not in graph})
    values = roots+operations
    slot = {v:i for i,v in enumerate(values)}
    deps, users = [0]*len(values), [0]*len(values)
    for v,(_,a,b,_) in graph.items():
        i = slot[v]
        deps[i] = (1<<slot[a])|(1<<slot[b])
        for parent in {a,b}:
            users[slot[parent]] |= 1<<i

    def indices(bits):
        while bits:
            bit = bits & -bits
            yield bit.bit_length()-1
            bits ^= bit

    known = (1<<len(roots))-1
    ready = sum(1<<i for i in range(len(roots),len(values)) if not (deps[i] & ~known))
    front = [(known,ready,known,(),0)]
    for _ in operations:
        candidates = {}
        for done,available,live,path,penalty in front:
            for i in indices(available):
                bit = 1<<i
                next_done = done|bit
                if next_done in candidates:
                    continue
                drop = sum(1<<a for a in indices(deps[i]) if not (users[a]&~next_done))
                next_live = live&~drop
                if next_live.bit_count()>=cap:
                    continue
                if users[i]:
                    next_live |= bit
                unlocked = sum(1<<j for j in indices(users[i]) if not (deps[j]&~next_done))
                next_ready = (available^bit)|unlocked
                candidate = (next_done,next_ready,next_live,(i,path),penalty+next_live.bit_count())
                candidates[next_done] = candidate
        if not candidates:
            return None
        front = nsmallest(width,candidates.values(),key=lambda state:(
            state[2].bit_count(),state[4],-state[1].bit_count(),state[0]))
    _,_,_,history,_ = front[0]
    scheduled = []
    while history:
        i,history = history
        scheduled.append(values[i])
    return emit_snapshot(snapshot,graph,cap,0,dict(zip(reversed(scheduled),range(len(graph)))))


def exact_snapshot_schedule(snapshot, graph, cap, seconds, order):
    """Model the complete instruction order and physical-register intervals together."""
    from ortools.sat.python import cp_model

    model = cp_model.CpModel()
    n = len(graph)
    steps = {v:model.new_int_var(1,n,f"step_{v}") for v in graph}
    model.add_all_different(steps.values())
    reads = defaultdict(list)
    for v,(_,a,b,_) in graph.items():
        for parent in sorted({a,b}):
            if parent in steps:
                model.add(steps[parent] < steps[v])
            reads[parent].append(steps[v])
    registers, lifetimes, locations = {}, [], []
    for v in sorted(set(reads)|set(graph)|set(snapshot.exit)):
        if snapshot.exit:
            if v in snapshot.exit:
                slot = model.new_constant(snapshot.exit[v])
            elif v in snapshot.roots:
                occupied = [r for r,value in enumerate(snapshot.entry) if value==v]
                slot = model.new_int_var_from_domain(cp_model.Domain.from_values(occupied),f"reg_{v}")
            else:
                slot = model.new_int_var(0,cap-1,f"reg_{v}")
            registers[v] = slot
            locations.append(model.new_fixed_size_interval_var(slot,1,f"slot_{v}"))
        start = steps.get(v,0)
        if v in snapshot.exit:
            end = n+1
        elif reads[v]:
            end = model.new_int_var(1,n,f"last_{v}")
            model.add_max_equality(end,reads[v])
        else:
            end = start+1
        duration = model.new_int_var(1,n+1,f"duration_{v}")
        lifetimes.append(model.new_interval_var(start,duration,end,f"live_{v}"))
    if locations:
        model.add_no_overlap_2d(lifetimes,locations)
    model.add_cumulative(lifetimes,[1]*len(lifetimes),cap)
    if order is not None:
        for i,v in enumerate(sorted(graph,key=order.__getitem__),1):
            model.add_hint(steps[v],i)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = seconds
    solver.parameters.num_search_workers = 4
    status = solver.solve(model)
    if status not in (cp_model.OPTIMAL,cp_model.FEASIBLE):
        return solver.status_name(status),None
    ordered = sorted(graph,key=lambda v:solver.value(steps[v]))
    if registers:
        program = [[op,solver.value(registers[a]),solver.value(registers[b]),solver.value(registers[v])]
                   for op,a,b,v in (graph[v] for v in ordered)]
    else:
        program = emit_snapshot(snapshot,graph,cap,0,dict(zip(ordered,range(n))))
    return solver.status_name(status),program


def solve_window(puzzle, program, snap, donors, engine, settings, stats):
    recipes,depth = catalogue(engine,puzzle,snap,donors,settings["width"],settings["pool"])
    order = None
    if settings["ordered"]:
        recipes,order = orient_catalogue(recipes,depth,snap,settings["recipe_limit"])
    stats["catalog_values"] += len(recipes)
    stats["catalog_recipes"] += sum(map(len,recipes.values()))
    if not snap.goals or snap.goals-recipes.keys():
        stats["missing_interface"] += 1
        return None
    novelty = settings["novel"]
    if len(recipes.keys()-snap.old) < novelty or snap.end-snap.start <= novelty:
        stats["insufficient_novel_values"] += 1
        return None
    model = RecipeModel(recipes,depth,snap,novelty,settings["ranked"],settings.get("require_live",False))
    if settings["live_checks"]:
        model.constrain_live_frontiers(order,snap,puzzle.registers,settings["live_checks"])
    stats["models"] += 1
    best = None
    for _ in range(settings["attempts"]):
        status, chosen = model.minimize(settings["seconds"])
        stats[f"highs_status_{status}"] += 1
        if not chosen:
            break
        graph = {model.variables[i][3]:model.variables[i] for i in chosen}
        if len(graph)!=len(chosen) or not snap.goals<=graph.keys():
            raise RuntimeError(f"{puzzle.id}: MILP incumbent violates value constraints")
        cyclic = unsupported_ids(model,chosen,snap.roots)
        if cyclic:
            stats["cyclic_incumbents"] += 1
            model.row([(i,1) for i in cyclic],upper=len(cyclic)-1)
            continue
        stats["acyclic_incumbents"] += 1
        middle = emit_snapshot(snap,graph,puzzle.registers,puzzle.id+str(snap.start),order)
        beam_width = settings.get("beam_width",0)
        if middle is None and beam_width and not snap.exit:
            stats["beam_schedule_attempts"] += 1
            middle = beam_register_schedule(snap,graph,puzzle.registers,order,beam_width)
            if middle is not None:
                stats["beam_schedule_success"] += 1
        schedule_seconds = settings.get("schedule_seconds",0)
        if middle is None and schedule_seconds:
            status,middle = exact_snapshot_schedule(snap,graph,puzzle.registers,schedule_seconds,order)
            stats[f"exact_scheduler_{status}"] += 1
        if middle is None:
            stats["register_rejections"] += 1
            model.row([(i,1) for i in chosen],upper=len(chosen)-1)
            continue
        full = program[:snap.start]+middle+program[snap.end:]
        ElfVM.verify(puzzle,full)
        states,outputs = trace(puzzle,full)
        exit_point = snap.start+len(middle)
        if any(states[exit_point][r]!=v for v,r in snap.exit.items()):
            raise RuntimeError(f"{puzzle.id}: suffix physical register mismatch")
        if len(set(outputs)-snap.old) < novelty or len(full)>=len(program):
            raise RuntimeError(f"{puzzle.id}: invalid structural replacement")
        best = full
        stats["verified_improvements"] += 1
        stats["new_values"] += len(set(outputs)-snap.old)
        model.row([(i,1) for i in range(model.binary_count)],upper=len(middle)-1)
    return best


def search_case(case):
    puzzle,program,donors,engine,settings = case
    ElfVM.verify(puzzle,program)
    states,outputs = trace(puzzle,program)
    live = suffix_live_registers(program)
    stats = Counter()
    best = None
    for start,end in windows(program,live,settings["style"],settings["windows"]):
        stats["attempted_snapshots"] += 1
        frozen = freeze(puzzle,program,states,outputs,live,start,end)
        if not frozen:
            stats["complex_exit_alias"] += 1
            continue
        stats["snapshot_goals"] += len(frozen.goals)
        improved = solve_window(puzzle,program,frozen,donors,engine,settings,stats)
        if improved is not None and (best is None or len(improved)<len(best)):
            best = improved
    return puzzle.id,best,dict(stats)


def check_known_rebuild(puzzle, previous, known):
    """Exercise MILP and register allocation on a supplied, replay-verified positive control."""
    ElfVM.verify(puzzle,previous)
    ElfVM.verify(puzzle,known)
    states, values = trace(puzzle,previous)
    snap = freeze(puzzle,previous,states,values,suffix_live_registers(previous),0,len(previous))
    known_states, known_values = trace(puzzle,known)
    depth = dict.fromkeys(puzzle.starts,0)
    recipes = {}
    for pc, ((op,i,j,_),v) in enumerate(zip(known,known_values,strict=True)):
        a,b = known_states[pc][i],known_states[pc][j]
        if v not in depth:
            depth[v] = 1+max(depth[a],depth[b])
            recipes[v] = [(op,a,b,v)]
    model = RecipeModel(recipes,depth,snap,12,True,True)
    status,chosen = model.minimize(8)
    if status != 0:
        raise RuntimeError("The positive-control graph was not solved")
    graph = {model.variables[i][3]:model.variables[i] for i in chosen}
    replay = emit_snapshot(snap,graph,puzzle.registers,puzzle.id,depth)
    if replay is None or len(replay) != len(known):
        raise RuntimeError("The positive-control graph did not produce the known instruction count")
    peak = ElfVM.verify(puzzle,replay)
    _,actual = trace(puzzle,replay)
    return {"before":len(previous),"after":len(replay),"peak_live":peak,
            "new_values":len(set(actual)-snap.old)}


def read_rows(path):
    csv.field_size_limit(131_072)
    with Path(path).open(newline="",encoding="utf-8-sig") as file:
        for row in csv.DictReader(file):
            yield row["id"],json.loads(row["program"])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("puzzles",type=Path)
    cli.add_argument("baseline",type=Path)
    cli.add_argument("out",type=Path)
    cli.add_argument("--donor",type=Path,action="append",default=[])
    cli.add_argument("--sample",type=int,default=32)
    cli.add_argument("--ids",nargs="+")
    cli.add_argument("--workers",type=int,default=8)
    cli.add_argument("--windows",type=int,default=4)
    cli.add_argument("--style",choices=("blocks","whole","mixed"),default="mixed")
    cli.add_argument("--width",type=int,default=36)
    cli.add_argument("--pool",type=int,default=85)
    cli.add_argument("--novel",type=int,default=12)
    cli.add_argument("--seconds",type=float,default=1.0)
    cli.add_argument("--attempts",type=int,default=2)
    cli.add_argument("--ranked",action="store_true")
    cli.add_argument("--ordered",action="store_true",
                     help="allow recipes consistent with one feasible incumbent order")
    cli.add_argument("--recipe-limit",type=int,default=20)
    cli.add_argument("--live-checks",type=int,default=0)
    cli.add_argument("--schedule-seconds",type=float,default=0,
                     help="try exact CP-SAT register assignment if the greedy allocator fails")
    cli.add_argument("--beam-width",type=int,default=0,
                     help="try alternate topological orders on regions without a pinned suffix")
    cli.add_argument("--require-live",action="store_true",
                     help="require each optional intermediate to feed another selected operation")
    args = cli.parse_args()
    if args.ranked and args.ordered:
        cli.error("choose free-order ranks or the fixed-order model")
    if args.live_checks and not args.ordered:
        cli.error("the live-frontier constraints require --ordered")
    args.out.mkdir(parents=True,exist_ok=True)
    engine = args.out/"bridge_catalog"
    compile_engine(Path(__file__).resolve().parent.parent/"bridge_catalog.cpp",engine)
    source = args.baseline.read_bytes()
    portfolio = dict(read_rows(args.baseline))
    score = sum(map(len,portfolio.values()))
    verify_portfolio(args.puzzles,source,score)
    ranked = sorted(SCORED_IDS,key=lambda k:(len(portfolio[k]),k))
    if args.sample:
        ranked = ranked[-min(720,len(ranked)):]
    selected = (args.ids or [ranked[i*len(ranked)//args.sample] for i in range(args.sample)]
                if args.sample else args.ids or ranked)
    selected = list(dict.fromkeys(selected))
    puzzles = read_puzzles(args.puzzles,selected)
    wanted = set(selected)
    donors = defaultdict(list)
    for dataset in args.donor:
        for k,program in read_rows(dataset):
            if k not in wanted or len(program)>len(portfolio[k])+8:
                continue
            ElfVM.verify(puzzles[k],program)
            _,values = trace(puzzles[k],program)
            donors[k].append(set(values)|set(puzzles[k].starts))
    settings = {key:getattr(args,key) for key in (
        "windows","style","width","pool","novel","seconds","attempts","ranked",
        "ordered","recipe_limit","live_checks","schedule_seconds","beam_width","require_live")}
    cases = [(puzzles[k],portfolio[k],donors[k],engine,settings) for k in selected]
    results = []
    totals = Counter()
    with ProcessPoolExecutor(max_workers=args.workers) as workers:
        for index,(k,candidate,stats) in enumerate(workers.map(search_case,cases),1):
            gain = len(portfolio[k])-len(candidate) if candidate else 0
            totals.update(stats)
            results.append({"id":k,"gain":gain,"stats":stats,"program":candidate})
            if index % 10 == 0 or gain or index == len(cases):
                print(f"{index}/{len(cases)} {k} saved={gain} {dict(totals)}",flush=True)
    winners = {r["id"]:r["program"] for r in results if r["gain"]>0}
    portfolio.update(winners)
    savings = sum(r["gain"] for r in results)
    output = args.out/"submission.csv"
    with output.open("w",newline="",encoding="utf-8") as file:
        writer = csv.writer(file,lineterminator="\n")
        writer.writerow(("id","program"))
        for k,program in portfolio.items():
            writer.writerow((k,json.dumps(program,separators=(",",":"))))
    verify_portfolio(args.puzzles,output.read_bytes(),score-savings)
    evidence = {"score":score-savings,"savings":savings,"count":len(selected),
                "input_sha256":hashlib.sha256(source).hexdigest(),"settings":settings,
                "stats":dict(totals),"results":results}
    (args.out/"evidence.json").write_text(json.dumps(evidence,indent=2)+"\n",encoding="utf-8")
    print(f"Verified {score-savings:,} across 1,000 puzzles. Saved {savings:,} on {len(winners)}.",
          flush=True)


if __name__ == "__main__":
    main()
