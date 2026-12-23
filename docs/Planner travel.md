# Planner travel · Phase 14.3

Copy the code next to a waypoint, paste it into GW2 chat and open the link in game. If clipboard access is blocked, copy the selected text manually. Travel requires an available waypoint. Scout does not inspect unlocks, contested state or the player's current position. It does not add waypoint fees automatically. Include travel expenses in the route cost.

## How to read the cards

- Thunderhead Peaks lists stops in route order. Tarir gates and Spirit Vale entrances are alternatives.
- For a moving train, use the map entry point and check the commander’s current location. For PvP, WvW, guild bounties and missing exploration areas, follow the contextual directions.
- Daily Catch links to the vendor. Check the Dashboard for the fishing location. Generic fishing and crafting routes use suggested starts.
- Exchange stops reuse the existing vendor links. Grouped runs show one set of directions.

## Data checks

Compare map names and codes in the [GW2 Wiki map link tables](https://wiki.guildwars2.com/wiki/Chat_link_format/0x04_codes) and the [community waypoint catalogue](https://github.com/AndreiJosan/gw2waypoints/blob/master/waywp.json). Older lists call Crown Pavilion the Collapse. Check current names before editing.

Additional location references include [Umbral Grotto](https://wiki.guildwars2.com/wiki/Umbral_Grotto), [Drizzlewood](https://www.ayinmaiden.com/gw2maps/drizzlewoodcoast), [Kourna](https://wiki.guildwars2.com/wiki/Bay_of_Gandara), [Thunderhead Peaks](https://www.ayinmaiden.com/gw2maps/thunderheadpeaks), [Seitung Province](https://www.ayinmaiden.com/gw2maps/seitungprovince), [Arborstone](https://www.ayinmaiden.com/gw2maps/arborstone), [Spirit Vale](https://wiki.guildwars2.com/wiki/Spirit_Vale), [Shaman’s Rookery](https://guildjen.com/shamans-rookery-jumping-puzzle-guide/) and [Ascalonian Catacombs](https://guildjen.com/ascalonian-catacombs-dungeon-guide/).

Automated tests check route coverage, map-link encoding, selected known IDs and rendered buttons. Test destinations in the game before release.
