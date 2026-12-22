"""Planner-only variants. Durations are planning allowances, not measured yields."""
from datetime import datetime, timezone
from functools import lru_cache
import json
from time import monotonic

from . import activity_catalogue
from .inventory import get
from .wallet import WalletError

# Parent interest, extra requirements, and an activity_catalogue row.
# Only compare complete runs of the same route. A sample replaces other loot.
SAMPLED = {'kourna','keepers','farm','riba','dragon','drizzle','doric','istan','sands','bitter','berry',
           'fish','amber','fractals','choir','boss','tarir','gerent'}

ROUTES = [
    ('fish', ('S4',), ('kourna', 'Kourna · Desert fishing', 'Fish Desert Fish holes in the Bay of Gandara with scorpions and process new legendary catches', 'Vundu', 'Solo', 'Easy', '25–30', True, 'PathOfFire')),
    ('meta', ('S5',), ('keepers', 'Drizzlewood · Cache keepers', 'Follow the southern cache train after Battle Cry and open 30 Enemy Supply Caches', 'Enemy_Supply_Cache', 'Open group', 'Medium', '10–20', False, 'PathOfFire')),
    ('meta', (), ('tarir', 'Auric Basin · Octovine', 'Join Battle in Tarir and choose the Amalgamated Gemstone from the daily chest', 'Battle_in_Tarir', 'Open group', 'Medium', '15–20', False, 'HeartOfThorns')),
    ('meta', (), ('gerent', 'Tangled Depths · Chak Gerent', 'Join King of the Jungle and choose the Amalgamated Gemstone from the daily chest', 'King_of_the_Jungle', 'Open group', 'Medium', '15–20', False, 'HeartOfThorns')),
    ('farm', ('S3',), ('doric', 'Lake Doric · Leather', 'Join a centaur farm in Lake Doric and salvage newly earned hides', 'Bloodstone-Warped_Hide', 'Open group', 'Medium', '20–30', False, 'HeartOfThorns')),
    ('farm', ('S4',), ('peaks', 'Thunderhead orb circuit', 'Collect in Deldrimor Cellars, Grand Lyceum, the Moorage valley and The Weeping Crest', 'Volatile_Magic_(object)', 'Solo', 'Easy', '30–45', False, 'PathOfFire')),
    ('explore', (), ('jade', 'Jade Gate chest', 'Reach the treetop Grand Chest just east of Jade Gate Waypoint in Echovald', 'Grand_Chest_(The_Echovald_Wilds)', 'Solo', 'Easy', '5–10', True, 'EndOfDragons')),
    ('gather', (), ('flax', 'Jaka Itzel flax', 'Descend northeast of Jaka Itzel Waypoint in Verdant Brink and harvest eight flax nodes', 'Node_farm', 'Solo', 'Easy', '5–10', True, 'HeartOfThorns')),
    ('farm', (), ('zen', 'Zen Daijun maze', 'Defeat the three champions with a group and loot all three final chests in Seitung Province', 'Magnificent_Chest_(Cantha_Darkness)', 'Open group', 'Medium', '20–35', False, 'EndOfDragons')),
    ('fish', (), ('amber', 'Ambergris fishing', 'Fish offshore for legendary catches and process only new fish', 'Chunk_of_Ancient_Ambergris', 'Solo', 'Easy', '20–30', True, 'EndOfDragons')),
    ('fish', (), ('catch', 'Daily Catch', 'Catch today’s rare fish and visit Taro Everclaw in Arborstone', 'Daily_Catch', 'Solo', 'Easy', '15–30', True, 'EndOfDragons')),
    ('farm', (), ('riba', 'Silverwastes RIBA', 'Follow a public RIBA train at Red Rock and rotate through Indigo, Blue and Amber', 'RIBA', 'Open group', 'Easy', '30–45', False, '')),
    ('meta', ('S4',), ('dragon', 'Dragonfall', 'Join the post-meta champion train and open Mistborn Coffers', 'Mistborn_Coffer', 'Open group', 'Medium', '12–20', False, 'PathOfFire')),
    ('meta', ('S5',), ('drizzle', 'Drizzlewood Coast', 'Start at Umbral Grotto and help capture southern bases', 'Drizzlewood_Coast', 'Open group', 'Medium', '30–50', False, 'PathOfFire')),
    ('farm', ('S4',), ('istan', 'Domain of Istan', 'Start at Chalon Docks and gather floating Volatile Magic', 'Volatile_Magic_(object)', 'Solo', 'Easy', '15–20', True, 'PathOfFire')),
    ('farm', ('S4',), ('sands', 'Sandswept Isles', 'Explore Atholma and collect floating Volatile Magic', 'Volatile_Magic_(object)', 'Solo', 'Easy', '15–20', True, 'PathOfFire')),
    ('farm', ('S3',), ('bitter', 'Bitterfrost Frontier', 'Explore around Sorrow’s Eclipse Sanctuary for Unbound Magic', 'Unbound_Magic', 'Solo', 'Easy', '15–20', True, 'HeartOfThorns')),
    ('gather', ('S3',), ('berry', 'Winterberries', 'Harvest fresh winterberries near the Svanir settlements', 'Fresh_Winterberry', 'Solo', 'Easy', '15–25', True, 'HeartOfThorns')),
    ('gather', (), ('iron', 'Rich iron', 'From Behem Waypoint find the vein below the Behem Gauntlet chest', 'Rich_Iron_Vein', 'Solo', 'Medium', '10–20', False, '')),
    ('festival', (), ('choir', 'Wintersday Bell Choir', 'Queue solo in Divinity’s Reach and complete both Easy songs', 'Bell_Choir_Ensemble', 'Solo', 'Easy', '5–10', False, '')),
]
KEYS = {row[0] for _, _, row in ROUTES}
REQUIRE = {
    'kourna': 'Long Live the Lich, skiff, scorpions and about 875–925 fishing power available',
    'keepers': 'Southern keeper train ready and 30 cache keys available',
    'farm': 'Active Silverwastes chest train and 50 Bandit Skeleton Keys available',
    'tarir': 'Tarir fits this session and its daily chest is unclaimed. Allow time to reach an active map.',
    'gerent': 'Chak Gerent fits this session and its daily chest is unclaimed. Allow time to reach an active map.',
    'doric': 'The Head of the Snake unlocked and a public leather farm active',
    'peaks': 'All or Nothing unlocked, Volatile Magic Resonance, flight and fresh orbs available',
    'jade': 'Can reach the Jade Gate treetop chest and have not opened it today',
    'flax': 'Can reach Jaka Itzel and have an Orichalcum sickle or equivalent',
    'zen': 'Group ready and all three maze chests still available today',
    'amber': 'Fishing, skiff and bait available',
    'catch': 'Checked today’s fish, access, fishing window and unused Arborstone trade',
    'dragon': 'War Eternal unlocked, champion train ready and 18 keys available',
    'drizzle': 'Drizzlewood map unlocked and southern push available',
    'istan': 'Daybreak unlocked and Volatile Magic collecting available',
    'sands': 'A Bug in the System unlocked and Volatile Magic collecting available',
    'bitter': 'A Crack in the Ice unlocked and Unbound Magic collecting available',
    'berry': 'A Crack in the Ice unlocked and sickle ready',
    'iron': 'Suitable mining pick and node access',
    'riba': 'Public RIBA train active on this map',
}
REMEMBER = {'flax', 'fish', 'gather', 'iron', 'berry', 'amber', 'istan', 'sands', 'bitter',
            'fractals', 'dungeons', 'roam'}
CURRENCY = {'peaks': 'Volatile Magic', 'choir': 'Karma', 'istan': 'Volatile Magic', 'sands': 'Volatile Magic', 'bitter': 'Unbound Magic',
            'berry': 'Fresh Winterberries (keep or convert to Unbound Magic)', 'drizzle': 'War Supplies'}
# Item, units per successful block, valuation basis.
DEFAULTS = {'iron': 10, 'gather': 9}
# Count only saleable components. Mixed gear uses the cheaper of both possible
# qualities and requires sufficient demand in either outcome.
GEAR = {'dragon': (85016, 84731), 'keepers': (84731, 83008)}
REFERENCES = {
    'kourna': ('https://www.reddit.com/r/Guildwars2/comments/1vqlwvx/', 'One 8-hour session, 61 legendary fish in 705 catches. Model uses 3 ambergris per 30 minutes. Enter bait and food costs. Short runs can yield zero.'),
    'farm': ('https://hardstuck.gg/gw2/guides/events/the-silverwastes-guide-to-riba/', 'Scenario of 50 opened chests. Counts one raw ambrite per chest only. Enter key costs if purchased.'),
    'riba': ('https://www.reddit.com/r/Guildwars2/comments/16joofd/', 'One 2023 report described about 8g in 30 minutes. Excluded from totals because prices and costs are unclear. Enter your own run to price RIBA.'),
    'dragon': ('https://wiki.guildwars2.com/wiki/Mistborn_Coffer', '18 coffers × 3 pieces of common or masterwork unidentified gear. Excludes rare drops and map currency.'),
    'keepers': ('https://wiki.guildwars2.com/wiki/Enemy_Supply_Cache', '30 caches × 2 pieces of masterwork or rare unidentified gear. This is the post-meta train only.'),
}
SALES = {
    'kourna': (96347, 61 * 30 // (8 * 60), 'Ancient Ambergris', 'Single Kourna sample · 61 legendary fish over 8 hours, rounded down'),
    'farm': (66670, 50, 'Lumps of Raw Ambrite', '50 chests · minimum ambrite only, excludes bags and other drops'),
    'dragon': (85016, 54, 'unidentified gear', '18 coffers × 3 · lower common or masterwork bid only'),
    'keepers': (84731, 60, 'unidentified gear', '30 caches × 2 · lower masterwork or rare bid only'),
    'tarir': (68063, 1, 'Amalgamated Gemstone', 'Daily choice only · excludes other loot'),
    'gerent': (68063, 1, 'Amalgamated Gemstone', 'Daily choice only · excludes other loot'),
    'jade': (96722, 1, 'Jade Runestone', 'Low end of 1–2 from one chest'),
    'zen': (96722, 3, 'Jade Runestones', 'Low end of 1–3 from each of three chests'),
    'flax': (74090, 8, 'Piles of Flax Seeds', 'Eight nodes at one pile per node'),
    'choir': (77604, 4, 'Wintersday Gifts', '2 gifts per successful Easy song'),
    'fractals': (75919, 2, 'Fractal Encryptions', 'One scale 1–20 completion'),
    'catch': (96347, 1, 'Ancient Ambergris', 'One successful Arborstone trade'),
    'amber': (96347, None, 'Ancient Ambergris', 'Your yield estimate'),
    'iron': (19699, None, 'Iron Ore', 'One full rich vein'),
    'gather': (19697, None, 'Copper Ore', 'Three full regular veins'),
}


@lru_cache(maxsize=1)
def _quotes(window):
    ids = {v[0] for v in SALES.values()} | {i for pair in GEAR.values() for i in pair}
    try:
        rows = get('commerce/listings?ids=' + ','.join(map(str, sorted(ids))))
    except (OSError, WalletError, ValueError):
        return {}
    stamp = datetime.now(timezone.utc).strftime('%H:%M UTC')
    quotes = {}
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, dict) or type(row.get('id')) is not int or row['id'] not in ids:
            continue
        # The prices summary counts demand at lower prices too. Only use
        # the highest valid level, regardless of the order of the response.
        levels = row.get('buys')
        if not isinstance(levels, list):
            continue
        best = max(((bid['unit_price'], bid['quantity']) for bid in levels
                    if isinstance(bid, dict) and all(type(bid.get(k)) is int and bid[k] > 0
                                                     for k in ('quantity', 'unit_price'))),
                   default=None)
        if best:
            quotes[row['id']] = (*best, stamp)
    return quotes


def quotes():
    return _quotes(int(monotonic() // 300))


def remembered():
    try:
        keys = json.loads(activity_catalogue.location().with_name('farm-access.json').read_text('utf-8'))
    except (OSError, ValueError):
        return set()
    return {k for k in REMEMBER if isinstance(keys, list) and k in keys}


def remember(keys):
    path = activity_catalogue.location().with_name('farm-access.json')
    activity_catalogue.save(sorted(keys & REMEMBER), path)
