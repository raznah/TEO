"""Fit flexible activities between recurring UTC events."""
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


# Minutes after midnight UTC modulo two hours. One reward per route per plan.
EVENTS = {'gerent': 30, 'tarir': 60, 'boss': 105}


def event_wait(row, minute):
    return (EVENTS[row['key']] - minute - row['extra']) % 120


def timed_pack(flexible, events, budget, minute):
    # For each set of used events, keep only the best score at each elapsed time.
    # Earlier states can wait, so later states with no score gain are dominated.
    groups = {}
    for i, row in enumerate(flexible):
        groups.setdefault(row.get('pool', i), []).append(row)
    best = (0, (), 0)
    for order in (list(groups.values()), list(groups.values())[::-1]):
        states = {0: {0: (0, ())}}
        for alternatives in [None] + order:
            if alternatives:
                for times in states.values():
                    frontier = tuple(times.items())
                    for row in alternatives:
                        for elapsed, (points, steps) in frontier:
                            end = elapsed + row['total']
                            score_now = points + row['value']
                            if end <= budget and score_now > times.get(end, (-1,))[0]:
                                times[end] = score_now, steps + (row,)
            # Adding a bit always advances to a later mask, including consecutive events.
            for mask in range(1 << len(events)):
                times = states.get(mask)
                if not times:
                    continue
                high = -1
                for elapsed in sorted(times):
                    points, steps = times[elapsed]
                    if points <= high:
                        del times[elapsed]
                        continue
                    high = points
                    if (points, -elapsed) > (best[0], -best[2]):
                        best = points, steps, elapsed
                    for i, event in enumerate(events):
                        bit = 1 << i
                        if mask & bit:
                            continue
                        wait = event_wait(event, minute + elapsed)
                        end = elapsed + wait + event['total']
                        if end > budget:
                            continue
                        future = states.setdefault(mask | bit, {})
                        gain = points + event['value']
                        if gain > future.get(end, (-1,))[0]:
                            future[end] = gain, steps + (dict(event, wait=wait),)
    return best[1]


def choose(rows, budget, minute, goal, target):
    rows = [r for r in rows if r['total'] + (event_wait(r, minute) if r['key'] in EVENTS else 0) <= budget]
    known = [r for r in rows if r['net'] is not None]
    fallback = goal == 'Profit' and not known
    if goal == 'Profit' and known:
        rows = [r for r in known if r['net'] > 0]
    best = max([1] + [r['net'] for r in known])
    rng = SystemRandom()
    for row in rows:
        row['value'] = score(row, 'Fun' if fallback else goal, target, best, rng)
    rows.sort(key=lambda r: -r['value'])
    flexible = [r for r in rows if r['key'] not in EVENTS]
    if goal == 'Profit':
        for row in list(flexible):
            for _ in range(1, row.get('repeats', 1)):
                # Further runs earn income points only. Never multiply preference bonuses.
                points = row['net']
                flexible.append(dict(row, value=points))
    events = [r for r in rows if r['key'] in EVENTS]
    if events:
        steps = timed_pack(flexible, events, budget, minute)
    else:
        _, steps, _ = pack(flexible, budget, 0)
    if goal == 'Balanced':
        # Keep the varied plan first. Use repeats only in the remaining time.
        free = budget - sum(r['total'] + r.get('wait', 0) for r in steps)
        copies = [dict(row, value=row['net']) for row in steps
                  for _ in range(1, row.get('repeats', 1)) if row['total'] <= free]
        if copies:
            _, fill, _ = pack(copies, free, 0)
            steps += tuple(dict(r, value=0) for r in fill)
    return steps, fallback
