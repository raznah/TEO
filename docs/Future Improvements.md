# TEO development roadmap

> I have two hours to play Guild Wars 2. What can I do today to have fun and make some gold?

Scout should answer with a playable plan that fits the player's time, goals, content access and preferences. A player who wants just one activity should see the strongest eligible choice first.

## Release plan

[Alpha.3](https://github.com/raznah/TEO/releases/tag/v0.1.0-alpha.3) added optional inventory review. The [alpha.4 release](alpha.4.md) includes Phases 10–13.3. The sections below record design goals and acceptance checks.

| Phase | Milestone | Status |
| --- | --- | --- |
| 9 | Inventory and dashboard fixes | Released in alpha.3 |
| 10 | Activities and preferences | Released in alpha.4 |
| 11 | Session Planner and conversions | Released in alpha.4 |
| 12 | Account capabilities and public events | Released in alpha.4 |
| 13 | Scheduled routes, pricing and compact Planner | Released in alpha.4 |

## Planned additions

- **All GW2 currencies** — Build a complete catalogue with balances, acquisition methods, spending options and profit estimates where supported. Separate wallet currencies from item currencies. Respect storage opt-ins and manual expansion and season selections.
- **In-game guides** — Cover Fractals, WvW, Dungeons, Raids and other activities. Explore an optional overlay.

## Next release after alpha.4

### Phase 14.3 · Planner travel

Implemented in development. [Route starts and travel instructions](Planner%20travel.md) cover the Planner catalogue and vendor stops. Verify chat links in game before release.

### BUG-003 · Keep the Inventory review when switching TEO pages

Implemented in Phase 14.1 on the development branch. After a successful scan, keep the generated item list and any displayed sale suggestions when the player visits another TEO page and returns in the same browser tab. Show the original scan time so the player knows when quantities and prices were checked. Returning must not trigger another scan.

- Keep Bank and Material Storage independently opt-in. Never include an unselected source.
- Limit the review to the current session and account. Discard it on Clear review, account or source changes, or session end. Keep saved protection rules. Never cache the API key with results.
- Acceptance check — scan each source separately and then both together. Open sale suggestions, visit Planner and Wallet, then return to Inventory. Confirm the same items, quantities and suggestions appear without another GW2 inventory request. Verify Clear review prevents restoration and a fresh scan replaces the previous results.

### Phase 14.2 · Character bag inventories and Item Finder

Implemented in development. Item Finder searches names and IDs, shows icons, totals and location counts, and keeps bound items out of sales. Character bags are a separate, default-off Inventory source alongside Bank and Material Storage. Let players choose which characters to scan. Show item quantities by character, exclude bound items from sale suggestions and apply existing protection rules once across selected sources. Verify that selecting Bank or Material Storage alone never reads character bags.

## Phase 9 · Account Intelligence

Give players a way to find items they already own that are worth selling.

- Add independent **Bank** and **Material Storage** switches, both off by default. Explain any extra API permissions before requesting them. Only read an enabled source.
- Rank tradable holdings by estimated proceeds after fees. Show quantity, storage location, unit price, quote time and assumptions about available buyers. Flag missing prices and exclude bound items.
- Support Protect all, Keep quantity and Unrestricted per item. Save rules locally and deduct a reserve once across selected sources.
- Keep selling optional and manual. Show proceeds from existing holdings separately from gold earned during play.
- Preserve manual balances and wallet-only keys. If one source fails, explain the gap and keep other recommendations available.

### Fixes for the next release

- **Currency icons.** Show the official GW2 icon immediately left of each of the eight currency names on Wallet and Exchange, including Scout cards and spending summaries. Check alignment on mobile, the selected comparison filter and text readability offline.
- **BUG-002 · Fixed in development.** One shared menu keeps Activities and Planner visible on every page.
- **Acceptance check for BUG-002.** Visit Dashboard, Fishing, Wallet, Exchange and Inventory on desktop and at mobile width. Verify the same eight primary tabs in the same order on every page, including inside the collapsed menu. Check that Exchange stays aligned with Wallet (BUG-001, fixed in alpha.3).
- Verify that manually selected expansions and seasons survive desktop restarts when the local server changes port. Preserve manual control and provide a clear reset.

**Completion check.** Test neither source, each source alone and both together. Confirm disabled sources make no requests. Check a missing permission, an unavailable quote and the same item held in both locations. Count each unit once. Test the dashboard at desktop and mobile widths.

## Phase 10 · Player Preferences (implemented in development)

Add a **Preferences** page and use **Activities** to answer “What would I enjoy today?” before the full planner is available.

- Let players select multiple interests and explicitly exclude activities. Unselected activities remain neutral. Exclusions always take priority.
- Offer solo or group play, difficulty and relaxed play as optional preferences. Keep content ownership separate from enjoyment.
- Save preferences locally across restarts, including changes to the desktop port. Provide edit and reset controls. No API key is required.
- Give each activity a stable ID, category, content requirements, group size, difficulty, typical duration and source. Explain why each suggestion matches.

| Interests | Initial choices |
| --- | --- |
| PvE | Fractals, raids, strikes, meta events, world bosses, dungeons, farming, guild missions |
| Competitive | WvW, roaming, PvP, ranked PvP |
| Casual and exploration | Fishing, gathering, exploration, jumping puzzles, achievements, festivals, crafting |

**Completion check.** A solo player who enjoys fishing and exploration and excludes raids receives accessible solo suggestions. A new player with no selections can browse the catalogue. If every match is excluded, explain why and offer to edit preferences.

## Phase 11 · Smart Session Planner

On the dashboard, ask **How much time do you have?** Offer 30 minutes, one hour, two hours and a custom duration in hours and minutes. Ask the player to choose a goal, then open the full plan in **Planner**.

| Goal | How Scout chooses |
| --- | --- |
| Profit | Maximize estimated net gold within the time budget. Also show net gold per hour. |
| Fun | Prioritize selected interests, preferred pace and variety, even when rewards are unpriced. |
| Balanced | Combine enjoyment and estimated returns. Explain the trade-off. |
| Progression | Favor activities that advance a goal the player selected. |
| Surprise me | Vary eligible suggestions while respecting exclusions and access. |

### Building a session

1. Filter by manually selected expansions and Living World seasons, required unlocks, explicit exclusions, group constraints and available time. Flag unconfirmed access. Never infer ownership from balances.
2. Check event start times and daily or weekly limits. Allow players to mark completed activities when account data is unavailable. Include travel, preparation, queueing and waiting in elapsed time.
3. Compare a single activity with combinations that fit. Use current quotes where available and document the source, age and uncertainty of duration and reward estimates. Subtract costs and fees. Keep existing assets and currency conversions separate from farmed income. Do not spend a balance or count a reward twice.
4. Show the top activity and an ordered itinerary with start times, durations, directions, expected net gold, gold per hour, remaining time and reasons. Let the player replace a step or shorten the session. Recalculate the rest.

**Completion check.** Test 30, 60, 120 and 45 minutes. A 40-minute activity with 10 minutes of travel cannot fit a 45-minute session. Reject overlapping events and completed daily rewards. Switching from Profit to Fun should change the choice when a preferred activity earns less. With no reliable prices, offer unpriced activities and explain the missing profit estimate.

### Phase 11 coverage

The first planner uses manual readiness and completion checks, one block per activity and a single timed world boss. Optional estimates cover activities without built-in valuations. Next steps include measured farming samples, more event schedules and finer-grained reward resets. Keep the planner separate from stored wealth.

## Phase 12 · Account capabilities and personalized planning

- 12.1 adds optional account checks from Wallet and Planner. Players choose which sections to read and can save equipment choices manually. Keep expansion and Living World access manual.
- 12.2 adds Solo + public events to Play style. Check event availability in game. Existing Solo and Group profiles keep their filters.
- 12.3 is planned to improve how Scout personalizes recommendations.

## Future work · Adaptive Scout

Let players opt into local feedback after each activity. Ask whether they enjoyed it, whether to hide it, how long it took and how much they earned after costs.

- Use feedback to adjust personal duration, earnings and enjoyment estimates. Keep community baselines separate and show when personal history changes a recommendation.
- Apply “Don't recommend again” immediately and provide an undo control. A single slow run should not permanently exclude an activity.
- Allow players to review, correct and delete feedback or disable personalization. Preserve explicit preferences when resetting learned estimates.

**Completion check.** Record a longer run and lower earnings, then verify that the next plan reflects the change. Verify hide, undo and reset across restarts. With feedback disabled, planning still works from the catalogue and explicit preferences.

## Continuing work

### Economy

- Improve estimates for Trade Contracts, Geodes and Bandit Crests with verified drop samples. Show sample sizes and retain manual estimates.
- Evaluate market depth and fee rounding. Compare the combined spending heuristic with small exhaustive test cases.

### Fishing and festivals

- Expand species and pool coverage. Review reports after game updates and improve same-day change detection.
- Verify festival schedules each year. Add official event descriptions and duration where supported.

### Other ideas

- Allow players to select a legendary crafting goal and optionally reserve its ingredients automatically.

- Consider a discreet, optional donation link to an external payment page.
- Evaluate a knowledge importer, richer festival recommendations, Scout artwork and route planning.
- Replace diagnostic prints with logging that excludes credentials. Extend type hints and test coverage.

## Phase 13 · Farming intelligence

- 13.1 started with daily gemstone choices and measured loot inputs. Continue verifying representative yields and event scheduling, especially for Easy solo and public farms.
- 13.2 will simplify Planner to time, goal and plan. Move detailed configuration to Advanced Settings before alpha.4.
- 13.3 will distinguish verified rewards, community samples, sparse data and personal records.
- 13.4 will add optional local farming history with review and deletion.
- 13.1.1 schedules Chak Gerent, Octovine and Shadow Behemoth, with optional missed-event replanning.
- 13.1.2 adds synchronized browser defaults and an explicit Planner save action.
- 13.1.3 adds a Kourna sample and partial loot models for Silverwastes, Dragonfall and Drizzlewood. Full RIBA, southern push and Volatile Magic route yields still need comparable samples.

### Currency coverage after 14.4

Wallet lists public API currencies and preserves unknown IDs. Item Finder covers six Season 3 items, six Season 4 items and Eternal Ice Shards. Extend item coverage, verify retired currencies, add curated acquisition and spending routes, and only price conversions with validated costs and market data. Public API descriptions alone do not establish profit or content ownership.

## Before wider public testing · Simplicity pass

Review every tab with a first-time player and a returning player. Keep one primary task and its result visible. Move setup into Advanced Settings, put explanations and fine controls behind clear labels, and remember useful choices. Run safe calculations in the background. Keep account scans opt-in, show freshness and failures, and make retries easy. Check mobile layouts, keyboard navigation and the time it takes to start playing. Preserve access to detailed breakdowns without making them required reading.

## Beta roadmap and release gates (2026-12-23)

Release numbers are targets, not promises.
Phase assignments remain subject to review.

| Release | Focus |
| --- | --- |
| v0.1.0-alpha.5 | Currency coverage, Planner improvements, validated waypoints and profitability intelligence |
| v0.1.0-alpha.6 | Core earnings and farming intelligence, account-aware recommendations |
| v0.1.0-alpha.7 | Feature freeze, stability, security, usability and validation |
| v0.2.0-beta.1 | Closed Beta with approximately 10-20 volunteer players |
| v0.2.0-beta.2 onward | Public Beta and community feedback |
| v1.0.0 | Official stable release |

### Beta acceptance criteria

- [ ] All core earnings features implemented.
- [ ] All in-game currencies catalogued.
- [ ] Wallet and item-based currencies distinguished.
- [ ] Acquisition and spending methods documented.
- [ ] Currency and profitability calculations validated.
- [ ] Recommendations respect content ownership.
- [ ] Farming estimates include sources and uncertainty.
- [ ] Activity-specific waypoint names and chat codes validated.
- [ ] One-click waypoint copying available in Planner.
- [ ] Multiple waypoints supported for farming routes.
- [ ] Fallback directions available where needed.
- [ ] Inventory profitability recommendations validated.
- [ ] Optional inventory access respects player consent.
- [ ] API keys and account information handled securely.
- [ ] No known critical or high-severity bugs.
- [ ] All automated tests pass.
- [ ] Installation tested on clean Windows computers.
- [ ] Signed automatic updates verified.
- [ ] API failures and missing data handled gracefully.
- [ ] First-run onboarding and user documentation available.
- [ ] Bug reporting process available.

### Features planned during Beta

- Discreet and entirely optional donation feature.
- Fractal guides.
- Dungeon guides.
- Raid guides.
- Strike Mission guides.
- WvW guides.
- Guides for additional GW2 content.
- Community feedback and usability improvements.

### Post-Beta and long-term development

- Optional in-game overlay similar to Blish HUD.
- Advanced in-game navigation.
- Expanded in-game guide integration.
- Continued Adaptive Scout development.
- Additional account-aware recommendations.

### Development and documentation policy

Every new feature idea must be recorded in the roadmap,
even when no implementation date has been assigned.

Each planned feature should include, where applicable:

- Feature name and description.
- Current implementation status.
- Priority.
- Target release.
- Dependencies.
- Acceptance criteria.

At the beginning of each development session, review
the roadmap, PROJECT_MEMORY.md and DEVLOG.md.

At the end of each development phase, update the
relevant documentation and implementation status.

Never silently discard a previously recorded idea.

Distinguish between proposed, planned, in development,
implemented, validated, released and deferred features.

During the pre-Beta feature freeze, prioritize testing,
security, accuracy and usability over new functionality.

The in-game overlay and comprehensive content guides
must not delay the release of TEO's core functionality.

## Phase 14.5 · Implemented, awaiting Windows validation

Wallet can refresh saved balances and selected inventory sources together. Inventory can remember a selection across restarts with explicit consent. Verify key replacement, expired reviews, partial failures, one-time imports and same-tab navigation before release. Background refresh currently runs while Wallet stays open. Cross-tab inventory sharing and unattended scans are outside this phase.

## Phase 14.5.1 · Implemented, awaiting live Windows validation

Supersedes the Wallet-open limitation above. One explicit account refresh can continue during same-tab navigation while TEO runs. Confirm 12 sources for Wallet, Bank, Material Storage and nine characters. Check partial failures, live timing, shutdown and returning from Planner. Keep automatic scans and cross-tab inventory sharing out of scope.


## Phase 14.5.1 recovery · Implemented, unreleased

Saved-wallet tests now isolate account-sources.json. Earlier test runs could erase remembered choices. Re-save affected selections once. Inventory restores saved choices without scanning when no current review exists, except on expiry of a one-time review. Verify after tests and restart with both storage sources and nine characters (12 including Wallet).

## Phase 14.6 · Implemented, unreleased

Events displays core bosses and four Heart of Thorns metas, with local countdowns, search, type filtering and copyable waypoints. Daily Catch is the design standard for waypoint actions.

Planned for later phases

Phase 14.6.1 implemented the event filters and favorites below.
- 14.6.2 adds estimated rewards and the option to add events to a session.
- 14.6.3 adds opt-in desktop reminders while TEO runs.
- 14.7 integrates the existing activity browser into Planner. Keep its discovery and preference features.

## Phase 14.6.1 · Implemented, unreleased

Persistent favorite events, favorites view, content and type filters, Advanced Settings integration and 18 additional metas. Review Shackles of the Ancients when the wiki confirms the revised rotation. More event coverage remains open.

Before Alpha.5, investigate why a two-hour Profit plan offered only two priced routes and eight Bell Choir runs. Check content, session confirmations, price availability and Kourna eligibility before changing the optimizer.
