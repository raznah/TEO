"""Daily schedule in UTC minutes. See docs/Event timers.md for sources."""
from .planner_travel import STOPS

# Planner shares these two-hour cycles, including its setup allowance.
EVENTS = {'gerent': 30, 'tarir': 60, 'boss': 105}


def timer(name, area, point, offset, interval=180, kind='World boss', content=None):
    starts = list(range(offset, 1440, interval)) if isinstance(offset, int) else offset
    return dict(name=name, area=area, point=point, starts=starts, kind=kind,
                content=content or ('Core' if kind == 'World boss' else 'HeartOfThorns'))


TIMERS = (
    timer('Admiral Taidha Covington', 'Bloodtide Coast', ('Laughing Gull', '[&BKgBAAA=]'), 0),
    timer('Svanir Shaman Chief', 'Wayfarer Foothills', ('Krennak’s Homestead', '[&BMIDAAA=]'), 15, 120),
    timer('Megadestroyer', 'Mount Maelstrom', ('Maelstrom’s', '[&BM0CAAA=]'), 30),
    timer('Fire Elemental', 'Metrica Province', ('Muridian', '[&BEcAAAA=]'), 45, 120),
    timer('The Shatterer', 'Blazeridge Steppes', ('Lowland Burns', '[&BE4DAAA=]'), 60),
    timer('Great Jungle Wurm', 'Caledon Forest', ('Twilight Arbor', '[&BEEFAAA=]'), 75, 120),
    timer('Modniir Ulgoth', 'Harathi Hinterlands', ('Junction Camp', '[&BLAAAAA=]'), 90),
    timer('Shadow Behemoth', 'Queensdale', STOPS['boss'], EVENTS['boss'], 120),
    timer('Inquest Golem Mark II', 'Mount Maelstrom', ('Old Sledge Site', '[&BNQCAAA=]'), 120),
    timer('Claw of Jormag', 'Frostgorge Sound', ('Earthshake', '[&BHoCAAA=]'), 150),
    timer('Tequatl the Sunless', 'Sparkfly Fen', ('Splintered Coast', '[&BNABAAA=]'),
          [0, 180, 420, 690, 960, 1140]),
    timer('Triple Trouble', 'Bloodtide Coast', ('Firthside Vigil', '[&BKoBAAA=]'),
          [60, 240, 480, 750, 1020, 1200]),
    timer('Karka Queen', 'Southsun Cove', ('Pearl Islet', '[&BNUGAAA=]'),
          [120, 360, 630, 900, 1080, 1380]),
    timer('Night bosses', 'Verdant Brink', ('Pact Encampment', '[&BAgIAAA=]'), 10, 120, 'Meta event'),
    timer('Chak Gerent', 'Tangled Depths', STOPS['gerent'], EVENTS['gerent'], 120, 'Meta event'),
    timer('Battle in Tarir · Octovine', 'Auric Basin', STOPS['south'], EVENTS['tarir'], 120, 'Meta event'),
    timer('Advancing on the Blighting Towers', 'Dragon’s Stand', ('Pact Base Camp', '[&BBAIAAA=]'),
          90, 120, 'Meta event'),
)


def meta(content, name, area, waypoint, code, minute, interval=120):
    return timer(name, area, (waypoint, code), minute, interval, 'Meta event', content)


TIMERS += (
    meta('PathOfFire', 'Casino Blitz', 'Crystal Oasis', 'Amnoon', '[&BLsKAAA=]', 5),
    meta('PathOfFire', 'Buried Treasure', 'Desert Highlands', 'Makali Outpost', '[&BGsKAAA=]', 60),
    meta('PathOfFire', 'The Path to Ascension', 'Elon Riverlands', 'Augury’s Shadow', '[&BFMKAAA=]', 90),
    meta('PathOfFire', 'Maws of Torment', 'The Desolation', 'The Darklands', '[&BKMKAAA=]', 60),
    meta('PathOfFire', 'Junundu Rising', 'The Desolation', 'Lair of the Forgotten', '[&BMEKAAA=]', 30, 60),
    meta('PathOfFire', 'Serpents’ Ire', 'Domain of Vabbi', 'Market Ruins', '[&BHQKAAA=]', 30),
    meta('S4', 'Death-Branded Shatterer', 'Jahai Bluffs', 'Venta Pass', '[&BJMLAAA=]', 75),
    meta('S4', 'The Oil Floes', 'Thunderhead Peaks', 'Revolution’s Heart', '[&BKYLAAA=]', 45),
    meta('S5', 'Metal Concert', 'Grothmar Valley', 'Wardowns', '[&BPgLAAA=]', 100),
    meta('S5', 'Drakkar and Spirits of the Wild', 'Bjora Marches', 'Still Waters Speaking', '[&BDkMAAA=]', 65),
    meta('EndOfDragons', 'Aetherblade Assault', 'Seitung Province', 'Daigo Ward', '[&BGUNAAA=]', 90),
    meta('EndOfDragons', 'Kaineng Blackout', 'New Kaineng City', 'Ministry Ward', '[&BBkNAAA=]', 0),
    meta('EndOfDragons', 'Gang War', 'The Echovald Wilds', 'Kropa', '[&BMwMAAA=]', 30),
    meta('EndOfDragons', 'The Battle for the Jade Sea', 'Dragon’s End', 'Jade Quarry', '[&BKIMAAA=]', 60),
    meta('SecretsOfTheObscure', 'Unlocking the Wizard’s Tower', 'Skywatch Archipelago', 'Droknar’s Light', '[&BL4NAAA=]', 60),
    meta('SecretsOfTheObscure', 'Defense of Amnytas', 'Amnytas', 'Bastion of the Natural', '[&BDQOAAA=]', 0),
    meta('JanthirWilds', 'A Titanic Voyage', 'Bava Nisos', 'Mantle’s Arrival', '[&BGEPAAA=]', 80),
    meta('VisionsOfEternity', 'Hammerhart Rumble!', 'Shipwreck Strand', 'Pub Canach', '[&BJEPAAA=]', 40),
)
