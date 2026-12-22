"""Presentation summaries. Keep the optimizer's original chronological steps intact."""
from collections import defaultdict


def itinerary(steps):
    groups = {}
    for index, step in enumerate(steps, 1):
        block = groups.setdefault(step['key'], dict(first=step, runs=[], minutes=0, amount=0,
                                                      costs=0, net=None if step['net'] is None else 0))
        block['runs'].append((index, step))
        block['minutes'] += step['total'] + step.get('wait', 0)
        if step.get('trade'):
            block['vendor'] = True
        block['costs'] += step['cost']
        block['amount'] += step.get('units', 0)
        if step['net'] is not None:
            block['net'] += step['net']
    return list(groups.values())


def explain(rows, blocked, steps, goal, convertible=()):
    sections = defaultdict(list)
    for key, name, reason in blocked:
        if reason == 'Outside your play style':
            group = 'Party size'
        elif 'exceeds' in reason:
            group = 'Difficulty'
        elif reason.startswith(('Requires', 'Check Living')):
            group = 'Content access'
        elif reason == 'Confirm readiness':
            group = 'Needs confirmation'
        elif reason == 'Excluded in Preferences':
            group = 'Excluded interests'
        else:
            group = reason
        sections[group].append((key, name, reason))
    chosen = {s['key'] for s in steps}
    for row in rows:
        if row['key'] in chosen:
            continue
        if row['key'] in convertible:
            group, reason = 'Other eligible routes', 'A different combination was selected'
        elif row['net'] is None:
            group, reason = 'Missing estimates', row['source']
        elif row['net'] <= 0 and goal == 'Profit':
            group, reason = 'No positive net', 'Costs meet or exceed proceeds'
        else:
            group, reason = 'Other eligible routes', 'A different combination was selected'
        sections[group].append((row['key'], row['interest'], reason))
    return dict(sections)
