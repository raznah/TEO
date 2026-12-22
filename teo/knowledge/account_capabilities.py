"""Read only selected GW2 account sections. No cached account data or key writes."""
from concurrent.futures import ThreadPoolExecutor
from time import monotonic
from urllib.parse import quote

from .inventory import get
from .wallet import WalletError

SCOPES = {'mounts': 'unlocks', 'masteries': 'progression', 'characters': 'characters'}


def label(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 160:
        raise ValueError
    return value.strip()


def array(value):
    if not isinstance(value, list):
        raise ValueError
    return value


def mounts(key):
    names = array(get('account/mounts/types', key))
    return sorted({label(item).replace('_', ' ').replace('-', ' ').title() for item in names})


def masteries(key):
    unlocked = array(get('account/masteries', key))
    if not unlocked:
        return []
    definitions = {}
    try:
        for record in array(get('masteries?ids=all&lang=en')):
            if isinstance(record, dict) and type(record.get('id')) is int:
                definitions[record['id']] = record
    except (WalletError, ValueError):
        pass
    result = []
    for row in unlocked:
        if not isinstance(row, dict) or type(row.get('id')) is not int:
            raise ValueError
        index = row.get('level')
        if index is None:
            continue
        if type(index) is not int or index < 0:
            raise ValueError
        track = definitions.get(row['id'], {})
        name = track.get('name') or f"Track #{row['id']}"
        levels = track.get('levels')
        count = len(levels) if isinstance(levels, list) and index < len(levels) else None
        tier = levels[index] if count else {}
        result.append(dict(name=label(name), trained=index+1, total=count,
                           latest=label(tier['name']) if isinstance(tier, dict) and tier.get('name') else ''))
    return sorted(result, key=lambda track: track['name'])


def characters(key):
    names = [label(n) for n in array(get('characters', key))]
    # Only core records. Bulk character responses can contain bags and equipment.
    deadline = monotonic() + 15

    def core(name):
        item = dict(name=name, profession=None, level=None)
        if monotonic() >= deadline or name in ('.', '..') or '/' in name:
            return item
        try:
            row = get('characters/' + quote(name, safe='') + '/core', key)
            if (isinstance(row, dict) and row.get('name') == name and
                    type(row.get('level')) is int and row['level'] > 0):
                item.update(profession=label(row.get('profession')), level=row['level'])
        except (WalletError, ValueError):
            pass
        return item

    with ThreadPoolExecutor(max_workers=3) as pool:
        return list(pool.map(core, sorted(names)))


def scan(key, requested):
    info = get('tokeninfo', key)
    if not isinstance(info, dict):
        raise ValueError
    permissions = array(info.get('permissions'))
    result = {}
    for section, fetch in [('mounts', mounts), ('masteries', masteries), ('characters', characters)]:
        if section not in requested:
            continue
        scope = SCOPES[section]
        if scope not in permissions:
            result[section] = dict(state='permission', permission=scope)
            continue
        try:
            result[section] = dict(state='ok', rows=fetch(key))
        except (WalletError, ValueError):
            result[section] = dict(state='unavailable')
    return result
