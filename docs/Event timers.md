# Events and waypoint maintenance

The schedule runs locally from UTC minute offsets in teo/knowledge/event_timers.py. It needs no API key. Check the system clock if times look wrong. Hover over the local start time for the UTC date and time.

Each event shows its next start. A recent start remains visible separately for ten minutes. The fifteen-minute starting-soon group is a planning aid. Events can finish early, fail or require preparation. Check map state, unlocks and contested waypoints in game.

## Schedule references

- [GW2 Wiki world boss schedule](https://wiki.guildwars2.com/wiki/World_boss#Full_schedule)
- [GW2 Wiki world boss waypoint table](https://wiki.guildwars2.com/wiki/Template:World_boss_table)
- [GW2 Wiki event timers](https://wiki.guildwars2.com/wiki/Event_timers)
- [GW2Atlas event schedule and chat codes](https://gw2atlas.com/en/tools/event-timer)

For Shadow Behemoth use Planner's Phinney start. For Tarir show Southwatch as one entrance. Planner lists all four. For Karka Queen check the active camp after reaching Southsun Cove.

## Adding destinations

Check both name and code against the destination. Supply the waypoint macro with a (name, code) pair. Include the shared navigation assets. Avoid page-specific clipboard handlers. On clipboard denial the prompt exposes the link for manual copying.

## Release checks

Check overlapping starts at 00:00 UTC, the previous day's late slots, a narrow screen, empty searches and clipboard denial. Paste representative links into GW2 chat and check the destination. Recheck the schedule after game updates.
