"""Price optional trades from this itinerary alone. No account or saved wallet reads."""
from itertools import combinations
from .wallet import plan

SOURCES = {'volatile': ('istan','sands','peaks'), 'unbound': ('bitter','berry'), 'karma': ('choir',)}
NAMES = {'volatile': 'Volatile Magic', 'unbound': 'Unbound Magic', 'karma': 'Karma'}
VENDORS = {'volatile': ('istan',), 'unbound': ('ember','fen'), 'karma': (None,)}


def evaluate(kind, earned, settings, access, prices, gifts, direct):
    """Choose one positive vendor offer per currency with its own upfront budget."""
    if not earned:
        return None, 'No new currency estimated'
    balance = dict(volatile=0, unbound=0, karma=0, coin=settings[kind], access=access)
    balance[kind] = earned
    # Use the same Exchange pricing and gift tiers, starting with empty currency pools.
    offers = plan(balance, prices, wintersday=kind == 'karma', gifts_used=settings['used'],
                  focus=NAMES[kind])['options']
    offers = [o for o in offers if o['zone'] in VENDORS[kind] and
              (o['zone'] is None or o['zone'] in settings['vendors'])]
    if not offers:
        return None, 'Check vendor access and expansion selections'
    for offer in offers:
        if not offer['qty'] or (offer['net'] or 0) <= 0:
            continue
        if kind == 'karma':
            if not gifts:
                return None, 'Gift bid unavailable'
            count = min(offer['qty'], max(0, gifts[1] - direct))
            if not count:
                return None, 'No remaining gift demand'
            if count != offer['qty']:
                offer['spend'] = sum(700 + 350 * (i // 10)
                                     for i in range(settings['used'], settings['used'] + count))
                offer['qty'] = count
            gross = gifts[0] * count
            offer['net'] = gross - (gross*5 + 99)//100 - (gross*10 + 99)//100
            if offer['net'] <= 0:
                return None, 'No positive net'
        return dict(offer, earned=earned, left=earned-offer['spend'],
                    stamp=gifts[2] if kind == 'karma' else settings['stamp']), ''
    if not any(o['qty'] for o in offers):
        return None, 'Below a purchase threshold, vendor budget or daily limit'
    if any(o['net'] is None and o['qty'] for o in offers):
        return None, 'Missing market bids'
    return None, 'Converting would not earn a profit'


def variants(rows, budget, goal, settings, access, prices, gifts):
    """One mutually exclusive choice per pool. Pool only sources included in that choice."""
    result = list(rows)
    for kind, keys in SOURCES.items():
        if not settings.get(kind):
            continue
        sources = [r for r in rows if r['key'] in keys and r.get('earned') and not r['override']]
        if not sources:
            continue
        for row in sources:
            result.remove(row)
        if kind == 'karma':
            base = sources[0]
            count = base['repeats'] if goal in ('Profit','Balanced') else 1
            sets = [(base,) * n for n in range(1, count+1)]
        else:
            sets = [group for n in range(1, len(sources)+1) for group in combinations(sources,n)]
        for group in sets:
            duration = sum(r['total'] for r in group)
            if duration > budget:
                continue
            earned = sum(r['earned'] for r in group)
            if kind == 'volatile' and earned > 2 * settings['orbs']:
                continue
            offer, why = evaluate(kind, earned, settings, access, prices, gifts,
                                  sum(r['units'] for r in group if r['item'] == 77604))
            if offer and duration + settings['minutes'] > budget:
                offer, why = None, 'No time for the vendor stop'
            if len(group) == 1 and group[0]['net'] is None:
                group[0]['source'] = why or 'Can be converted after farming'
            # Keep the no-trade alternative so a short session can still fit direct loot.
            for trade in ([None, offer] if offer else [None]):
                direct = sum(r['net'] if r['net'] is not None else -r['cost'] for r in group)
                net = direct + trade['net'] if trade else (direct if all(r['net'] is not None for r in group) else None)
                if trade and net <= 0:
                    continue
                parts = [dict(r, repeats=1) for r in group]
                delay = settings['minutes'] if trade else 0
                if trade:
                    for part in parts:
                        part['pooled'] = True
                    parts[-1]['trade'] = dict(trade, routes=', '.join(dict.fromkeys(r['interest'] for r in group)),
                                              combined=net, minutes=duration+delay)
                    parts[-1]['vendor_minutes'] = delay
                    parts[-1]['total'] += delay
                    if kind != 'karma':
                        for part in parts:
                            part['net'] = -part['cost']
                            part['kind'] = 'Farm costs'
                            part['source'] = 'Included in the pooled conversion above'
                            part['confidence'] = 'Conditional yield'
                result.append(dict(group[0], pool=kind, parts=parts, net=net, total=duration+delay,
                                   repeats=1, score=sum(r['score'] + 1 for r in group)-1
                                   if kind != 'karma' else group[0]['score']))
    return result


def expand(steps):
    expanded = []
    for step in steps:
        if 'parts' not in step:
            expanded.append(step)
            continue
        for part in step['parts']:
            expanded.append(dict(part, value=step['value']/len(step['parts'])))
    return tuple(expanded)
