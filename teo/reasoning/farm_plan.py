from teo.knowledge import farm_routes as farms
from teo.knowledge.session_inputs import reward
from .activities import catalogue


def options(prefs, access, festival):
    cards = catalogue(prefs, access, festival)
    for card in cards:
        if card['key'] == 'gather':
            card.update(title='Mine three fresh Copper Ore veins around Shaemoor', source='Gathering')
        if card['key'] == 'fractals':
            card.update(title='Complete a scale 1–20 fractal and sell unopened encryptions',
                        source='Fractal_Encryption')
    for parent, seasons, row in farms.ROUTES:
        key = row[0]
        if key == 'choir' and (festival or {}).get('id') != 'wintersday':
            continue
        settings = dict(prefs)
        if parent in prefs:
            settings[key] = prefs[parent]
        card, = catalogue(settings, access, festival, {'Farm': [row]})
        if key == 'kourna' and not card['blocked'] and 'EndOfDragons' not in access:
            card['blocked'] = 'Requires End of Dragons'
        if seasons:
            card['season'] = seasons[0]
        if not card['blocked'] and not set(seasons).issubset(access):
            card['blocked'] = 'Check Living World access in Wallet · ' + seasons[0]
        cards.append(card)
    return cards


def value(key, gross, cost, units, bids):
    if gross is not None or key not in farms.SALES:
        net, source = reward(key, gross, cost, 0, None)
        return net, source, 1
    item, fixed, label, basis = farms.SALES[key]
    count = fixed or units
    if not count:
        return None, f'Enter your expected {label} per block', 1
    if key in farms.GEAR:
        options = [bids.get(i) for i in farms.GEAR[key]]
        if any(not quote or quote[1] < count for quote in options):
            return None, 'Insufficient bids for both gear qualities', 1
        bid = min(options, key=lambda quote: quote[0])
    else:
        bid = bids.get(item)
    if not bid or bid[1] < count:
        return None, f'{count} × {label} · bid unavailable or insufficient demand', 1
    price, depth, stamp = bid
    net, _ = reward(key, count * price, cost, 0, None)
    if not fixed and units != farms.DEFAULTS.get(key):
        basis = 'Your yield estimate'
    source = f'{basis} · {count} × {label} · GW2 bid {price}c each · {stamp} · fees deducted'
    return net, source, depth // count
