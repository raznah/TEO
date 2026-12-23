from datetime import datetime, timedelta, timezone
from flask import Blueprint, abort, jsonify, render_template, request
from .wallet_routes import local_only, private
from .knowledge.activity_catalogue import read, IDS
from .knowledge.festivals import get_current_festival
from .knowledge.session_inputs import GOALS, CONFIRM, LIMIT, EXTRA
from .knowledge.wallet import EXPANSIONS, SEASONS
from .knowledge import farm_routes as farms
from .reasoning.farm_plan import options, value
from .reasoning.session_plan import choose, EVENTS, event_wait
from .reasoning.wallet import money
from .knowledge.planner_travel import travel
from .reasoning.exchange import STARTS
from .reasoning.session_exchange import variants, expand
from .knowledge.wallet import prices as exchange_prices
from .reasoning.plan_review import itinerary, explain


ALL = IDS | farms.KEYS
CHECK = CONFIRM | farms.REQUIRE


bp = Blueprint('planner', __name__)
bp.before_request(local_only)
bp.after_request(private)


def number(value, upper, default=0):
    if value is None or value == '':
        return default
    if type(value) is not int or not 0 <= value <= upper:
        abort(400)
    return value


def selected(values, allowed):
    if not isinstance(values, list) or not all(isinstance(k, str) and k in allowed for k in values):
        abort(400)
    return set(values)


def conversion_settings(data, festival):
    values = data.get('conversion', {})
    if not isinstance(values, dict):
        abort(400)
    vendors = selected(values.get('vendors', []), {'istan','fen','ember'})
    winter = (festival or {}).get('id') == 'wintersday'
    if values.get('minutes') == 0:
        abort(400)
    vm = number(values.get('vm'), 10000)
    um = number(values.get('um'), 10000)
    return dict(volatile=vm*10000 if 'istan' in vendors else 0,
                unbound=um*10000 if vendors & {'fen','ember'} else 0,
                karma=10000 if winter and values.get('karma') is True else 0,
                used=number(values.get('used'), 100), vendors=vendors,
                consume=values.get('consume') is True, orbs=number(values.get('orbs'),250,250),
                minutes=number(values.get('minutes'),60,5))


def session_yield(key, amount, estimate, cfg):
    if key in ('istan', 'sands', 'peaks') and cfg['volatile']:
        # A manually supplied VM override is still capped by the remaining pickups.
        return min(amount, cfg['orbs']*2)
    if key == 'berry' and cfg['unbound']:
        bushes = number(estimate.get('bushes'),100)
        return bushes * 5 + (min(bushes, amount)*15 if cfg['consume'] else 0)
    if key == 'bitter' and cfg['unbound']:
        return amount
    if key == 'choir' and cfg['karma']:
        return amount
    return 0


@bp.post('/planner/equipment')
def equipment():
    payload = request.get_json()
    if isinstance(payload, dict):
        visible = selected(payload.get('visible'), farms.REMEMBER)
        keys = selected(payload.get('keys'), visible) | (farms.remembered() - visible)
    else:
        keys = selected(payload, farms.REMEMBER)
    try:
        farms.remember(keys)
    except OSError:
        return 'Could not save unlocks', 503
    return '', 204


@bp.get('/settings/session')
@bp.route('/planner', methods=['GET', 'POST'])
def planner():
    try:
        prefs = read()
    except (OSError, ValueError):
        return 'Check your saved preferences and reload.', 503
    now = datetime.now(timezone.utc)
    festival = get_current_festival(now.date())
    if request.method == 'GET':
        return render_template('session_planner.html', winter=(festival or {}).get('id') == 'wintersday', confirm=CHECK, limits=LIMIT | dict.fromkeys(('catch', 'jade', 'zen', 'flax', 'tarir', 'gerent'), 'daily'),
                               saved=farms.remembered(), permanent=farms.REMEMBER,
                               references=farms.REFERENCES, sampled=farms.SAMPLED, sale=farms.SALES, defaults=farms.DEFAULTS, currencies=farms.CURRENCY,
                               cards=options(prefs, EXPANSIONS | SEASONS, festival), extra=EXTRA)
    data = request.get_json()
    if not isinstance(data, dict) or data.get('goal') not in GOALS:
        abort(400)
    goal = data['goal']
    budget = number(data.get('minutes'), 480)
    target = data.get('target', '')
    if not budget or not isinstance(target, str) or (target and target not in ALL):
        abort(400)
    access = selected(data.get('access'), EXPANSIONS | SEASONS)
    ready = selected(data.get('ready'), ALL)
    skip = selected(data.get('skip'), ALL)
    estimates = data.get('estimates', {})
    if not isinstance(estimates, dict):
        abort(400)
    cfg = conversion_settings(data, festival)
    ore = number(data.get('ore'), 10000, farms.DEFAULTS['gather'])
    rows, unavailable = [], []
    bids = None
    for card in options(prefs, access, festival):
        key = card['key']
        reason = card['blocked']
        if key in skip:
            reason = 'Done or skipped'
        elif not reason and key in CHECK and key not in ready:
            reason = 'Confirm readiness'
        if reason:
            unavailable.append((key, card['interest'], reason))
            continue
        estimate = estimates.get(key, {})
        if not isinstance(estimate, dict):
            abort(400)
        gross = number(estimate.get('gross'), 100000000, None)
        cost = number(estimate.get('cost'), 100000000)
        extra = number(estimate.get('extra'), 480, EXTRA.get(key, 5))
        duration = int(card['minutes'].split('–')[-1])
        units = number(estimate.get('units'), 10000, ore if key == 'gather' else farms.DEFAULTS.get(key, 0))
        sample = None
        if key in farms.SAMPLED and gross is None:
            runs = number(estimate.get('runsObserved'), 1000)
            loot = number(estimate.get('lootObserved'), 100000000, None)
            if bool(runs) != (loot is not None):
                return jsonify(error='Enter both sample fields or leave both blank.'), 400
            if runs:
                gross = loot // runs
                sample = f'Personal sample · {loot}c across {runs} runs · {gross}c gross per run'
        if key == 'amber' and 'units' not in estimate and gross is None:
            minutes = number(estimate.get('sampleMinutes'), 10000)
            caught = number(estimate.get('sampleCount'), 10000)
            if minutes:
                units = caught * duration // minutes
                sample = f'Personal sample · {caught} in {minutes} min, rounded down'
        if duration + extra > budget:
            unavailable.append((key, card['interest'], 'Too long for this session'))
            continue
        if key in farms.SALES and gross is None and (farms.SALES[key][1] or units) and bids is None:
            bids = farms.quotes()
        net, source, depth = value(key, gross, cost, units, bids or {})
        if sample:
            source = sample + ' · ' + (source if units or gross is not None else 'Less than one projected unit')
        repeats = 1
        if (key in ('choir', 'fractals') and data.get('repeat') is True and
                gross is None and net and net > 0):
            repeats = min(depth, budget // (duration + extra))
        currency = farms.CURRENCY.get(key)
        amount = number(estimate.get('currency'), 1000000,
                        {'peaks':296, 'bitter':40, 'choir':2000}.get(key,0))
        earned = session_yield(key, amount, estimate, cfg)
        consumed = min(amount, number(estimate.get('bushes'),100)) if key == 'berry' and cfg['consume'] else 0
        if key in ('istan','sands','peaks') and cfg['volatile']:
            amount = earned
        kind = 'Direct coin' if key == 'dungeons' and gross is None else 'Item sales'
        sale = farms.SALES.get(key) if gross is None else None
        quantity = (sale[1] or units) if sale else 0
        if net is None:
            confidence = 'Insufficient data'
        elif gross is None and key == 'kourna':
            confidence = 'Low confidence · one angler, variable yield'
        elif gross is None and key in ('farm','dragon','keepers'):
            confidence = 'Partial loot · assumes all chests opened'
        elif gross is not None or (sale and not sale[1] and units != farms.DEFAULTS.get(key)):
            confidence = 'Player estimate'
        else:
            confidence = 'Wiki-based estimate · assumes completion'
        rows.append(dict(card, source_page=card['source'], duration=duration, extra=extra, total=duration + extra,
                         net=net, source=source, cost=cost, repeats=repeats, kind=kind,
                         reference=farms.REFERENCES.get(key) if sale else None,
                         confidence=confidence, currency=currency, amount=amount, earned=earned, consumed=consumed, override=gross is not None,
                         units=quantity, item=sale[0] if sale else None, label=sale[2] if sale else ''))
    prices = {}
    if any(r['earned'] and r['key'] != 'choir' and not r['override'] for r in rows):
        prices, cfg['stamp'] = exchange_prices()
        prices = dict(prices)
    if bids and 77604 in bids:
        prices['77604'] = bids[77604][0]
    else:
        prices.pop('77604', None)
    start = datetime.now(timezone.utc).replace(second=0, microsecond=0) + timedelta(minutes=1)
    if 'deadline' in data:
        cutoff = number(data['deadline'], 10**11)
        budget = min(budget, (cutoff - int(start.timestamp())) // 60)
        if budget < 1:
            return jsonify(error='Session ended'), 409
    deadline = int(start.timestamp()) + budget * 60
    minute = start.hour * 60 + start.minute
    # Account for the event wait before counting routes that fit.
    for row in rows.copy():
        if row['key'] in EVENTS and event_wait(row, minute) + row['total'] > budget:
            unavailable.append((row['key'], row['interest'], 'Event outside session'))
            rows.remove(row)
    candidates = variants(rows, budget, goal, cfg, access, prices, (bids or {}).get(77604))
    steps, fallback = choose_with_demand(candidates, bids or {}, budget, minute, goal, target)
    steps = expand(steps)
    trades = [r['trade'] for r in steps if 'trade' in r]
    convertible = {p['key'] for c in candidates if c.get('pool') and (c['net'] or 0) > 0
                   for p in c['parts']}
    elapsed = 0
    for step in steps:
        step['travel'] = travel(step['key'], festival)
        step['begin'] = start + timedelta(minutes=elapsed)
        elapsed += step['extra'] + step.get('wait', 0)
        if step['key'] in EVENTS:
            step['departure'] = step['begin'] + timedelta(minutes=step.get('wait', 0))
        step['play'] = start + timedelta(minutes=elapsed)
        elapsed += step['duration']
        if 'trade' in step:
            step['trade']['stop'] = STARTS.get(step['trade'].get('zone') or 'karma')
            step['trade']['begin'] = start + timedelta(minutes=elapsed)
            elapsed += step['vendor_minutes']
    breakdown = {}
    for step in steps:
        if step['net'] is not None:
            kind = step['kind']
            breakdown[kind] = breakdown.get(kind, 0) + step['net']
    priced = [r['net'] for r in steps if r['net'] is not None]
    conversion = sum(t['net'] for t in trades)
    total = sum(priced) + conversion if priced else None
    if trades:
        breakdown['Potential currency conversion'] = conversion
    review = explain(rows, unavailable, steps, goal, convertible)
    # Surface routes that can use built-in pricing without a personal loot estimate.
    checks = [(key, label) for key, label, _ in review.get('Needs confirmation', [])
              if key == 'dungeons' or (key in farms.SALES and
                                       (farms.SALES[key][1] or key in farms.DEFAULTS))]
    return render_template('_session_result.html', deadline=deadline, checks=checks, steps=steps, goal=goal, fallback=fallback,
                           trades=trades, vendor_time=cfg["minutes"], blocks=itinerary(steps), review=review, requirements=CHECK,
                           eligible=len(rows), priced=sum(r['net'] is not None or r['key'] in convertible for r in rows),
                           top=max(steps, key=lambda x: x['value'], default=None),
                           target_missing=goal == 'Progression' and not any(s['key'] == target for s in steps),
                           money=money, breakdown=breakdown, total=total, partial=len(priced) < len(steps),
                           elapsed=elapsed, remaining=budget-elapsed, unavailable=unavailable)


def choose_with_demand(rows, bids, budget, minute, goal, target):
    # Shared bids can be exhausted by two different routes even when each fits alone.
    steps, fallback = choose([r.copy() for r in rows], budget, minute, goal, target)
    for item in (96347, 96722, 68063, 84731):
        sellers = [r for r in steps if r['item'] and r['net'] is not None
                   and item in farms.GEAR.get(r['key'], (r['item'],))]
        if sellers and sum(r['units'] for r in sellers) > bids[item][1]:
            alternatives = (choose_with_demand([r for r in rows if r['key'] != seller['key']],
                                               bids, budget, minute, goal, target) for seller in sellers)
            return max(alternatives, key=lambda answer: sum(r['value'] for r in answer[0]))
    return steps, fallback
