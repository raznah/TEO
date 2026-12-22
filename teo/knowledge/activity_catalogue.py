"""Starter activities. Minute ranges are editorial planning estimates."""
from pathlib import Path
import json
import os
import tempfile

# ID, interest, example, Wiki page, party, difficulty, minutes, relaxed, access
ROWS = [
    ('fractals', 'Fractals', 'Try a tier one fractal', 'Fractals_of_the_Mists', '5', 'Medium', '15–30', False, ''),
    ('raids', 'Raids', 'Learn Vale Guardian in Spirit Vale', 'Spirit_Vale', '10', 'Hard', '45–90', False, 'HeartOfThorns'),
    ('strikes', 'Strikes', 'Take on Aetherblade Hideout', 'Aetherblade_Hideout', '10', 'Hard', '20–40', False, 'EndOfDragons'),
    ('meta', 'Meta events', 'Defend a Silverwastes fort', 'The_Silverwastes', 'Open group', 'Medium', '20–40', False, ''),
    ('boss', 'World bosses', 'Join a Shadow Behemoth fight', 'Shadow_Behemoth', 'Open group', 'Easy', '10–20', True, ''),
    ('dungeons', 'Dungeons', 'Play Ascalonian Catacombs story mode', 'Ascalonian_Catacombs', '5', 'Medium', '25–45', False, ''),
    ('farm', 'Farming', 'Follow a Silverwastes chest train', 'Lost_Bandit_Chest', 'Open group', 'Easy', '20–40', True, ''),
    ('guild', 'Guild missions', 'Join a guild bounty', 'Guild_Bounty', 'Guild group', 'Medium', '15–30', False, ''),
    ('wvw', 'WvW', 'Follow a commander in the Borderlands', 'World_versus_World', 'Squad', 'Medium', '30–60', False, ''),
    ('roam', 'Roaming', 'Capture a sentry in WvW', 'Sentry', 'Solo', 'Hard', '10–20', False, ''),
    ('pvp', 'PvP', 'Queue for unranked Conquest', 'Conquest', '5 per side', 'Medium', '15–25', False, ''),
    ('ranked', 'Ranked PvP', 'Queue for a ranked match in season', 'Ranked_Arena', 'Team', 'Hard', '15–25', False, ''),
    ('fish', 'Fishing', 'Cast a line in Queensdale with fishing unlocked', 'Fishing', 'Solo', 'Easy', '15–30', True, 'EndOfDragons'),
    ('gather', 'Gathering', 'Gather ore and wood around Shaemoor', 'Gathering', 'Solo', 'Easy', '10–20', True, ''),
    ('explore', 'Exploration', 'Discover the vistas of Queensdale', 'Queensdale', 'Solo', 'Easy', '15–30', True, ''),
    ('jump', 'Jumping puzzles', 'Climb the Shaman’s Rookery', 'Shaman%27s_Rookery', 'Solo', 'Medium', '10–25', False, ''),
    ('achieve', 'Achievements', 'Find a missing Kryta Explorer area', 'Kryta_Explorer', 'Solo', 'Easy', '15–30', True, ''),
    ('festival', 'Festivals', 'Explore the festival hub', 'Festival', 'Solo', 'Easy', '10–20', True, ''),
    ('craft', 'Crafting', 'Discover a new recipe at a crafting station', 'Discovery', 'Solo', 'Easy', '10–20', True, ''),
]
GROUPS = {'PvE': ROWS[:8], 'Competitive': ROWS[8:12], 'Casual and exploration': ROWS[12:]}
IDS = {row[0] for row in ROWS}


def validate(data):
    if not isinstance(data, dict):
        raise ValueError
    result = {}
    for key, options in [('play', ('Solo', 'Solo + public events', 'Group')), ('difficulty', ('Easy', 'Medium', 'Hard')),
                         ('pace', ('Relaxed',))] + [(i, ('Enjoy', 'Exclude')) for i in sorted(IDS)]:
        value = data.get(key, '')
        if value not in ('', *options):
            raise ValueError
        if value:
            result[key] = value
    return result


def location():
    return Path(os.getenv('LOCALAPPDATA') or Path.home()) / 'TEO' / 'preferences.json'


def read():
    try:
        return validate(json.loads(location().read_text(encoding='utf-8')))
    except FileNotFoundError:
        return {}


def save(values, path=None):
    path = path or location()
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
    try:
        temp.write_text(json.dumps(values), encoding='utf-8')
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
