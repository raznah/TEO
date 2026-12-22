"""Public prices only. No account data or inventory requests."""
from datetime import datetime, timezone
from functools import lru_cache
from time import monotonic

from .inventory import get
from .wallet import WalletError

GOALS = ('Balanced', 'Profit', 'Fun', 'Progression', 'Surprise me')
# Editorial travel, setup and matchmaking allowances in minutes.
EXTRA = {'fractals': 10, 'raids': 20, 'strikes': 15, 'dungeons': 10,
         'pvp': 10, 'ranked': 10, 'wvw': 15, 'guild': 10, 'farm': 10}
CONFIRM = {'fish': 'Fishing unlocked and bait ready',
           'guild': 'Guild mission ready now', 'ranked': 'Ranked queue available',
           'farm': 'Chest train and keys ready', 'meta': 'Fort defence available',
           'raids': 'Raid access and team ready', 'strikes': 'Strike accessible',
           'gather': 'Mining pick ready', 'fractals': 'Fractal access ready',
           'wvw': 'WvW available', 'roam': 'WvW available',
           'craft': 'Materials and recipe ready', 'dungeons': 'Story mode accessible'}
LIMIT = {'raids': 'weekly', 'dungeons': 'daily', 'boss': 'daily', 'strikes': 'daily',
         'fractals': 'daily', 'guild': 'weekly'}


@lru_cache(maxsize=1)
def _ore(window):
    try:
        bid = get('commerce/prices/19697')['buys']
        if all(type(bid[k]) is int and bid[k] > 0 for k in ('unit_price', 'quantity')):
            return bid['unit_price'], bid['quantity'], datetime.now(timezone.utc).strftime('%H:%M UTC')
    except (WalletError, KeyError, TypeError, OSError):
        pass
    return None


def ore_bid():
    return _ore(int(monotonic() // 300))


def reward(key, gross, cost, ore, bid):
    # A user-entered gross replaces the built-in estimate, never adds to it.
    if gross is not None:
        source = 'Your gross loot estimate'
    elif key == 'dungeons':
        return 6300 - cost, 'Story completion + first daily bonus (direct coin)'
    elif key == 'gather' and ore and bid and bid[1] >= ore:
        gross = ore * bid[0]
        source = f'{ore} Copper Ore target × {bid[0]}c bid at {bid[2]}'
    else:
        return None, 'No reliable sale estimate'
    fees = sum((gross * rate + 99) // 100 for rate in (5, 10))
    return gross - fees - cost, source + ' less estimated Trading Post fees'
