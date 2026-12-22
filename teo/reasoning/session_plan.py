"""One block per activity. Pack flexible blocks around the timed world boss."""
from random import SystemRandom


def score(row, goal, target, best, rng):
    gold = row['net'] or 0
    fun = 1 + row['score']
    if goal == 'Profit':
        return gold
    if goal == 'Balanced':
        return fun + 8 * max(0, gold) / best
    if goal == 'Progression':
        return fun + (1000 if any(r['key'] == target for r in row.get('parts', [row])) else 0)
    if goal == 'Surprise me':
        return rng.random() * 10
    return fun


def pack(rows, before, after):
    # Map minutes used on each side of the event to the best feasible itinerary.
    states = {(0, 0): (0, (), ())}
    choices = {}
    for i, row in enumerate(rows):
        choices.setdefault(row.get('pool', i), []).append(row)
    for alternatives in choices.values():
        # All choices from one pool start at the same frontier, so they cannot stack.
        frontier = list(states.items())
        for row in alternatives:
            duration = row['total']
            for (a, b), (value, left, right) in frontier:
                for x, y, first in ((a + duration, b, True), (a, b + duration, False)):
                    if x > before or y > after:
                        continue
                    new = value + row['value']
                    if new > states.get((x, y), (0,))[0]:
                        states[x, y] = (new, left + (row,) if first else left,
                                        right if first else right + (row,))
    return max(states.values(), key=lambda result: result[0])


def choose(rows, budget, minute, goal, target):
    # Shadow Behemoth pre-event starts at 01:45 UTC and every two hours.
    for row in rows:
        if row['key'] == 'boss':
            row['wait'] = (105 - minute - row['extra']) % 120
    rows = [r for r in rows if r['total'] + r.get('wait', 0) <= budget]
    known = [r for r in rows if r['net'] is not None]
    fallback = goal == 'Profit' and not known
    if goal == 'Profit' and known:
        rows = [r for r in known if r['net'] > 0]
    best = max([1] + [r['net'] for r in known])
    rng = SystemRandom()
    for row in rows:
        row['value'] = score(row, 'Fun' if fallback else goal, target, best, rng)
    rows.sort(key=lambda r: -r['value'])
    flexible = [r for r in rows if r['key'] != 'boss']
    if goal == 'Profit':
        for row in list(flexible):
            for _ in range(1, row.get('repeats', 1)):
                # Further runs earn income points only. Never multiply preference bonuses.
                points = row['net']
                flexible.append(dict(row, value=points))
    value, steps, _ = pack(flexible, budget, 0)
    for boss in (r for r in rows if r['key'] == 'boss'):
        gap = boss['wait']
        while gap + boss['total'] <= budget:
            points, left, right = pack(flexible, gap, budget - gap - boss['total'])
            if points + boss['value'] > value:
                value = points + boss['value']
                wait = gap - sum(r['total'] for r in left)
                steps = left + (dict(boss, wait=wait),) + right
            gap += 120
    if goal == 'Balanced':
        # Keep the varied plan first. Use repeats only in the remaining time.
        free = budget - sum(r['total'] + r.get('wait', 0) for r in steps)
        copies = [dict(row, value=row['net']) for row in steps
                  for _ in range(1, row.get('repeats', 1)) if row['total'] <= free]
        if copies:
            _, fill, _ = pack(copies, free, 0)
            steps += tuple(dict(r, value=0) for r in fill)
    return steps, fallback
