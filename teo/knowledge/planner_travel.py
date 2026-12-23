"""Reviewed starting points. Codes identify map waypoints, not unlocks.
Cross-check names against https://github.com/AndreiJosan/gw2waypoints/blob/master/waywp.json
and the GW2 Wiki Chat link format/0x04 codes tables. See docs/Planner travel.md.
"""

STOPS = {
    'kourna': ('Allied Encampment', '[&BFcLAAA=]'),
    'base': ('Base Camp', '[&BGQMAAA=]'),
    'north': ('Northwatch', '[&BN0HAAA=]'),
    'east': ('Eastwatch', '[&BGwIAAA=]'),
    'south': ('Southwatch', '[&BAIIAAA=]'),
    'west': ('Westwatch', '[&BAYIAAA=]'),
    'gerent': ('Ley-Line Confluence', '[&BPUHAAA=]'),
    'doric': ('Red Leaf Retreat', '[&BK8JAAA=]'),
    'ruins': ("History's End", '[&BLsLAAA=]'),
    'deck': ('Observation Deck', '[&BLkLAAA=]'),
    'moorage': ('Moorage', '[&BLoLAAA=]'),
    'jade': ('Jade Gate', '[&BPkMAAA=]'),
    'flax': ('Jaka Itzel', '[&BOAHAAA=]'),
    'zen': ('Village', '[&BJ4MAAA=]'),
    'arbor': ('Arborstone', '[&BGMNAAA=]'),
    'camp': ('Camp Resolve', '[&BH8HAAA=]'),
    'dragon': ('Pact Command', '[&BN4LAAA=]'),
    'istan': ('Chalon Docks', '[&BAkLAAA=]'),
    'sands': ('Atholma', '[&BEMLAAA=]'),
    'bitter': ("Sorrow's Eclipse", '[&BH0JAAA=]'),
    'iron': ('Behem', '[&BP0BAAA=]'),
    'winter': ('Crown Pavilion', '[&BCwDAAA=]'),
    'fort': ('Fort Marriner', '[&BDAEAAA=]'),
    'raid': ('Aerodrome', '[&BCAJAAA=]'),
    'boss': ('Phinney', '[&BPMAAAA=]'),
    'cat': ('Ascalonian Catacombs', '[&BIYBAAA=]'),
    'fish': ("Ojon's Lumbermill", '[&BPkAAAA=]'),
    'town': ('Shaemoor', '[&BO8AAAA=]'),
    'jump': ('Zelechor Hot Springs', '[&BHcBAAA=]'),
    'market': ('Trader’s Forum', '[&BBAEAAA=]'),
    'bash': ('Might and Main', '[&BIUDAAA=]'),
    'cliffs': ('Bazaar Docks', '[&BBwHAAA=]'),
}

# Multiple stops are presented in order. Tarir gates are alternatives.
ROUTES = {
    'kourna': ('kourna', 'In Kourna, follow the coast around the fortress to the bay south of Gandara. Launch your skiff in open water.'),
    'keepers': ('base', 'Join the active southern commander in Drizzlewood. Use the map to airdrop near the moving train.'),
    'drizzle': ('base', 'Leave Umbral Grotto with the southern push. Follow the active objectives.'),
    'tarir': ('north east south west', 'Choose one gate in Auric Basin. Follow its lane into Tarir.'),
    'gerent': ('gerent', 'Pick a lane at the confluence and join its defenders before the event.'),
    'doric': ('doric', 'Travel to the northeastern Watchtower Cliffs in Lake Doric and meet the group below the centaur camp.'),
    'peaks': ('ruins deck moorage', 'Start in the ruins for the cellars. Use the deck for the upper keep and Grand Lyceum, then follow the valley from the Moorage toward the Weeping Crest.'),
    'jade': ('jade', 'Look east in Echovald and climb to the canopy above the gate.'),
    'flax': ('flax', 'Descend northeast from the village to the flax patch on the jungle floor.'),
    'zen': ('zen', 'In Seitung Province take the raptor taxi to Zen Daijun Temple. Enter the maze at Spirit Vestibule.'),
    'amber': ('zen', 'Suggested start in Seitung Province. Head to the coast and take your skiff out to offshore fishing holes.'),
    'catch': ('arbor', 'Check Daily Catch on Dashboard for today’s fishing location. This waypoint is for the hand-in at Taro Everclaw.'),
    'riba': ('camp', 'Head to Red Rock Bastion in the Silverwastes, then follow the train through Indigo, Blue and Amber.'),
    'meta': ('camp', 'Follow the active defense marker to a threatened Silverwastes fort.'),
    'farm': ('camp', 'Join the chest commander in the Silverwastes. The next dig site moves with the train.'),
    'dragon': ('dragon', 'Join the active Dragonfall commander. Use a closer unlocked camp if the train has already left.'),
    'istan': ('istan', 'Follow the floating orbs along the waterfront at Chalon Docks.'),
    'sands': ('sands', 'Start on the Atholma waterfront and follow the orbs around the island.'),
    'bitter': ('bitter', 'Check the sanctuary and nearby frozen lake for orbs.'),
    'berry': ('bitter', 'Ride toward the Svanir settlements and follow the berry nodes on your minimap.'),
    'iron': ('iron', 'Enter Behem Gauntlet in Blazeridge Steppes. Look below the chest for the rich vein.'),
    'choir': ('winter', 'Follow the Wintersday activity marker in Divinity’s Reach to the Bell Choir host.'),
    'fractals': ('fort', 'Enter the fractal portal at Fort Marriner in Lion’s Arch.'),
    'raids': ('raid flax', 'Use the Spirit Vale portal in the Aerodrome, or enter from east of Jaka Itzel in Verdant Brink.'),
    'strikes': ('arbor', 'Use the strike mission entrance in Arborstone and select Aetherblade Hideout.'),
    'boss': ('boss', 'Head into Godslost Swamp in Queensdale and follow the active boss markers.'),
    'dungeons': ('cat', 'Use the nearby dungeon entrance in Plains of Ashford and choose story mode.'),
    'guild': ('', 'Open Guild Missions and check the assigned bounty. Meet your guild at the target’s current map marker.'),
    'wvw': ('', 'Open World vs. World, join the commander’s Borderlands map and use an available team spawn.'),
    'roam': ('', 'Open World vs. World and enter a borderland. Ride from a friendly spawn to an enemy sentry.'),
    'pvp': ('', 'Open the PvP panel and queue for unranked Conquest from your current map.'),
    'ranked': ('', 'Open the PvP panel and check season availability before joining the ranked queue.'),
    'fish': ('fish', 'Head northwest to Lake Delavan in Queensdale and look for fishing holes.'),
    'gather': ('town', 'Leave Shaemoor and follow copper node markers in the nearby hills.'),
    'explore': ('town', 'Start in western Queensdale and follow the unvisited vista icons.'),
    'jump': ('jump', 'Enter the cave south of the hot springs in Wayfarer Foothills.'),
    'achieve': ('', 'Check Kryta Explorer in the Achievements panel. Choose the closest unlocked waypoint to a missing area.'),
    'craft': ('market', 'In Lion’s Arch follow the crafting station icon for your discipline.'),
    'festival': ('', 'Check the active festival announcement for travel instructions.'),
}

FESTIVALS = {
    'wintersday': ('winter', 'Follow the Wintersday markers around the Crown Pavilion.'),
    'shadow_of_the_mad_king': ('market', 'Look for Halloween activities near the Mystic Forge in Lion’s Arch.'),
    'dragon_bash': ('bash', 'Follow the Dragon Bash markers in Hoelbrak.'),
    'festival_of_the_four_winds': ('cliffs', 'Follow the path up through the bazaar in the Labyrinthine Cliffs.'),
}


def travel(key, festival=None):
    stops, hint = ROUTES.get(key, ('', 'Check the activity guide for the starting location.'))
    if key == 'festival':
        stops, hint = FESTIVALS.get((festival or {}).get('id'), (stops, hint))
    return [STOPS[name] for name in stops.split()], hint
