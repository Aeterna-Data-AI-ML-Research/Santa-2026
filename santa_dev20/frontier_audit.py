"""Measure which intermediate values a shorter public program needed."""

from benchmark import ElfVM
from six_target_rebuild import numeric_trace


def pair_results(left, right, limit):
    """Enumerate legal results of applying an operation to two positive values."""
    high, low = max(left, right), min(left, right)
    if high + low <= limit:
        yield high + low
    if high > low:
        yield high - low
    if low > 1 and high * low <= limit:
        yield high * low
    if high % low == 0:
        yield high // low


def inventory_recipes(values, starts, limit):
    """Recover all producers using only the supplied inventory of arithmetic values."""
    ordered = sorted(values)
    candidates = {value: set() for value in values - starts}
    for i, left in enumerate(ordered):
        for right in ordered[:i + 1]:
            for result in pair_results(left, right, limit):
                if result in candidates and result != left and result != right:
                    candidates[result].add((left, right))
    return {value: sorted(parents) for value, parents in sorted(candidates.items())}


def mandatory_values(puzzle, old_values):
    """Count values that cannot be deleted, even when producers may change."""
    starts = set(puzzle.starts)
    recipes = inventory_recipes(old_values, starts, puzzle.limit)
    ban = {value: 1 << i for i, value in enumerate(recipes)}
    all_cases = (1 << len(ban)) - 1
    reachable = dict.fromkeys(old_values, 0)
    reachable.update(dict.fromkeys(starts, all_cases))
    while True:
        changed = False
        for value, parents in recipes.items():
            possible = reachable[value]
            for left, right in parents:
                possible |= reachable[left] & reachable[right]
            possible &= ~ban[value]
            if possible != reachable[value]:
                reachable[value] = possible
                changed = True
        if not changed:
            break
    deletable = all_cases
    for target in puzzle.targets:
        deletable &= reachable[target]
    return len(ban) - deletable.bit_count()


def audit_replacement(puzzle, before, after):
    before_peak = ElfVM.verify(puzzle, before)
    after_peak = ElfVM.verify(puzzle, after)
    old_trace, old_masks = numeric_trace(puzzle, before)
    new_trace, new_masks = numeric_trace(puzzle, after)
    starts = set(puzzle.starts)
    old_values = starts | {row[3] for row in old_trace}
    new_values = starts | {row[3] for row in new_trace}
    fresh = new_values - old_values
    recipes = inventory_recipes(old_values | new_values, old_values, puzzle.limit)
    available = old_values.copy()
    layer_counts = []
    while fresh - available:
        recovered = {value for value in fresh - available
                     if any(left in available and right in available for left, right in recipes[value])}
        if not recovered:
            raise ValueError(f"{puzzle.id}: the published program has unreachable values")
        layer_counts.append(len(recovered))
        available.update(recovered)
    old_cones = {target: {row[3] for i, row in enumerate(old_trace) if mask & (1 << i)}
                 for target, mask in old_masks.items()}
    changed = sum(any(row[3] not in old_cones[target]
                      for i, row in enumerate(new_trace) if mask & (1 << i))
                  for target, mask in new_masks.items())
    return {"before": len(before), "after": len(after), "novel_values": len(fresh),
            "old_mandatory": mandatory_values(puzzle, old_values), "discovery_layers": layer_counts,
            "changed_branches": changed, "before_peak": before_peak, "after_peak": after_peak}
