"""Small user-local Events preferences, independent of the desktop launch port."""
import json
from threading import Lock

from . import activity_catalogue
from .event_timers import TIMERS
from .wallet import EXPANSIONS, SEASONS

CONTENT = {'Core': 'Core Tyria', **EXPANSIONS, 'S4': 'Living World Season 4 (LW4)',
           'S5': 'Icebrood Saga (LW5)'}
NAMES = {event['name'] for event in TIMERS}
_lock = Lock()


def valid(data):
    if not isinstance(data, dict) or data.keys() - {'favorites', 'kind', 'scope', 'only', 'access'}:
        return False
    if data.get('kind', '') not in ('', 'World boss', 'Meta event') or type(data.get('only', False)) is not bool:
        return False
    if data.get('scope', '') not in ('', 'mine', *CONTENT):
        return False
    for field, allowed in [('access', EXPANSIONS | SEASONS), ('favorites', NAMES)]:
        items = data.get(field, [])
        if not isinstance(items, list) or not all(isinstance(v, str) and v in allowed for v in items):
            return False
        if len(set(items)) != len(items):
            return False
    return True


def preferences(changes=None):
    path = activity_catalogue.location().with_name('events.json')
    with _lock:
        try:
            values = json.loads(path.read_text(encoding='utf-8'))
            if not valid(values):
                values = {}
        except (FileNotFoundError, ValueError):
            values = {}
        if changes is not None:
            if not valid(changes):
                raise ValueError
            values.update(changes)
            activity_catalogue.save(values, path)
        return values
