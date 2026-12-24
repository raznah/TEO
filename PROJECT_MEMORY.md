# TEO project memory

## Current baseline

Daniel's Tyrian Economic Optimizer is a Windows companion for Guild Wars 2. Scout recommends activities and currency conversions. Alpha.3 added inventory review. Alpha.4 is in preparation through Phase 13.3 with the highest-bid quantity correction. Daniel reported 160 application and 8 desktop tests passing on Windows. The packaged build and upgrade from alpha.3 still need verification. The desktop app runs Flask through Waitress on loopback and opens the default browser. Source development uses Flask debug mode.

On 2026-12-21 Daniel confirmed a successful update from the previous executable. He also confirmed wallet import, saved credentials and refresh. The Windows application suite passed 49 tests. Git pushes alone do not distribute signed builds.

## Project map

- Read [AGENTS.md](AGENTS.md) for development and Git rules. Daniel generally handles commits and pushes manually. The development branch is `fishing-knowledge-update`.
- [README](README.md) covers setup. [Architecture](docs/Architecture.md) lists routes, sources and state. [DEVLOG](DEVLOG.md) records shipped milestones.
- Python, Flask, Jinja, Bootstrap and custom CSS serve the interface. Local JSON supplies game knowledge. SQLite remains a proposal. Keep retrieval in `teo/knowledge/`, ranking in `teo/reasoning/` and presentation in templates and browser scripts.
- The dashboard and Fishing use the shared base template. Wallet and Exchange use `wallet.html`. Activities and Planner are placeholders.

## Development checks

From the repository root in Windows PowerShell, use the existing virtual environment.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe app.py
```

Check Dashboard, Fishing, Wallet and Exchange. The [desktop build](desktop/README.md) runs the application and desktop suites in a separate environment. Pass the version explicitly.

## Fishing

Local JSON supplies festivals, Daily Catch routes, manual rotation, species, pools and geography. Species metadata cites the GW2 Wiki. GET /market/fishing uses the public GW2 commerce prices endpoint for 96347 and 95673. Bid quotes are cached in memory for five minutes. The 24 guide records have example holes and maps. Vendor eligibility uses the GW2 Wiki Daily Catch lists, independently of catch locations.

## Known issues

- Wiki reports can lag game updates. Only catalogued species have guide links and manual overrides.
- Scout loads GET `/daily-catch` asynchronously. The visible dashboard polls every three minutes. The per-user cache at ~/.teo/daily-catch-v1.json lasts 15 minutes for current reports or 3 minutes otherwise and expires at UTC midnight.

## Daily Catch maintenance

Current manual entries override Wiki results per vendor. Clearing them restores automatic retrieval. Verify in game or check the UTC date on https://wiki.guildwars2.com/wiki/Daily_Catch. Run `python -m teo.knowledge.daily_rotation ROUTE=FISH_ID` with all known supported entries together, separated by spaces. Use IDs from fish_species.json and its exchange_routes. Each run replaces the entire tracked daily_rotation.json. Keep personal snapshots out of commits. Use `python -m teo.knowledge.daily_rotation --clear` after game updates. Scout groups shared limits and ranks by ambergris, without tracking completed trades.

## Windows desktop

Build-TEO.ps1 uses a separate build venv. See desktop/README.md for signing, release tags, recovery and desktop settings. Treat the encrypted private key and password as secrets. Never publish without Daniel's approval. Desktop instances use Waitress on 127.0.0.1 and %LOCALAPPDATA%/TEO. The normal Flask development workflow remains available.

## Wallet

GET /wallet supports manual balances and one-time or saved Account + Wallet access. After verification, Save & import stores the key in Windows Credential Manager under TEO/GuildWars2/Wallet. Opening Wallet refreshes it. Forget key removes the credential. Never log the key. Balances are not persisted. Compare Karma, Volatile Magic or Unbound Magic. Public bids refresh every five minutes. Check wallet_yields.json against the linked community drop tables when updating. Ranking assumes separate budgets, 15% fees and no market depth. Daily purchases are manual. Phase 7 uses independent manual expansion and season selections saved in browser localStorage across imports. Never infer ownership from account flags or balances. Season checks assume all episodes.

## Exchange

/exchange uses the Wallet blueprint protections, saved credentials and browser content selections. Prices include instant-buy costs for blood promotion. Heavy Crafting Bags assume three equally likely tier 6 drops. Trade Contracts, Geodes and Bandit Crests require manual gross loot estimates in copper. Zero means unknown. Never infer content from balances. Combined plans try each first trade, then fill by return on coin cost with a common gold reserve and currency balances. No reinvestment or optimality guarantee.

## Agreed roadmap · 2026-12-21

Use the [development roadmap](docs/Future%20Improvements.md) for scope and completion checks. Phases 9–12 are planned. The goal is to recommend one activity or a complete session based on available time, preferred activities and expected net gold.

1. **Account Intelligence.** Start with BUG-001 and desktop preference persistence. Add separate, default-off Bank and Material Storage options. Preserve wallet-only use and distinguish sales of existing items from farming income.
2. **Player Preferences.** Add a selectable activity catalogue, exclusions and fun suggestions. Keep enjoyment separate from manually selected content access.
3. **Smart Session Planner.** Support custom hours and minutes, Profit, Fun, Balanced, Progression and Surprise me. Include setup and travel, schedules, limits and uncertainty.
4. **Adaptive Scout.** Use optional local feedback on enjoyment, time and earnings. Allow undo and reset.

Keep the roadmap current after each milestone and record delivered functionality in DEVLOG.md.

## Next release · Currency icons

Wallet and Exchange use the shared currency macro and official GW2 render URLs in wallet.css. Keep each name visible with the icon on its left. Update the CSS mapping when adding currencies. The closed comparison field shows the selected icon. Native option menus remain text-only. Check all eight icons in the Windows build before publishing.

## Phase 9 development · Inventory review

At Phase 9, new saved keys must pass wallet validation and /v2/tokeninfo checks for account, wallet and inventories. Old wallet refresh and one-time wallet imports still work. Never automatically scan storage. GET /wallet/inventory defaults both sources off. This tab remembers source selections across refreshes via sessionStorage. Clear review resets both. Never store one-time keys or scan results. POST /wallet/inventory accepts explicit scans, protection updates and rule reads using the existing loopback and origin checks. A one-time key never changes the saved key. Preserve these distinctions.

Only protection settings persist in %LOCALAPPDATA%/TEO/inventory-rules.json (shared by item ID across keys for the Windows user). Never store holdings. Aggregate unbound quantities across enabled sources, reserve once, exclude missing bids, limit estimates to buy orders and deduct estimated fees. Keep sale proceeds outside farming income. Never trade for the player. The shared menu now gives Exchange a separate list item (BUG-001). Verify real inventory imports and desktop startup before release.

Inventory labels come from the public GW2 items endpoint independently of Trading Post availability. Cache public names in memory only. Keep bound or unverified items out of sale suggestions even when their names are known. Lookup by numeric ID remains available.

Inventory review and suggestions rank sellable surplus by estimated net stack value by default, with a per-item bid sort option. Recalculate after protection edits. Keep priced reserves, unavailable quotes and bound items out of sale suggestions.

Development shutdown: python app.py runs Werkzeug without the automatic code reloader. Restart manually after Python edits. Ctrl+C and desktop tray exit stop new inventory work and cancel queued batches. In-flight network calls may take time to finish.

## Phase 10 · Player preferences and BUG-002

Activities and Preferences share navigation with Dashboard, Fishing, Wallet, Exchange and Inventory. Phase 11 activates Planner. The 19 activity examples use editorial duration estimates, not measured earnings. Exclusions, party size and maximum difficulty filter picks. Enjoyed interests rank first, then relaxed pace. Ties follow catalogue order. Suggest another activity cycles through eligible picks without saving changes. Ineligible activities are collapsed by default.

Preferences are local to the OS user in %LOCALAPPDATA%/TEO/preferences.json on Windows and survive port changes. Wallet content selections remain separate and browser-origin specific. A new port may require selecting expansions again. No API key is needed for either new page.

## Phase 11 · Session planner (local development)

Dashboard and /planner offer 1–480 minutes and five goals. Never infer unlocks or count stored wealth. Content comes from the same manual browser choices as Activities. Temporary confirmations, completions, skipped steps and estimates reset on reload. Replacing a step regenerates the whole itinerary. Durations use the catalogue upper bound plus setup. Only Shadow Behemoth has a timed start. Check other events, groups and reset eligibility manually.

Built-in valuations cover a user-adjustable Copper Ore target at public bids and first daily story dungeon coin. Other activities require player estimates or remain unpriced. Profit optimizes priced blocks only. Balanced and Fun are heuristics. See session_inputs.py, session_plan.py and tests/test_session_planner.py. No API key is required.

## Phase 11.1 · Farming intelligence

Planner variants inherit the parent preference. The server checks Wallet content selections, manual unlocks and party limits. The starred equipment selections are saved only on request in farm-access.json next to preferences.json. Completion, timing and yield inputs remain temporary. No new key scopes or private inventory reads.

Planner pricing now batches public bids for copper, iron, ambergris, Wintersday Gifts and Fractal Encryptions. Only new sales count. Magic, berries and supplies stay separate. Daily Catch covers one fresh Arborstone exchange. Repeats are limited to eligible priced Bell Choir and fractal runs, including setup and costs. Balanced fills gaps after choosing distinct activities. All durations are planning estimates. No assumed random drop rates or community gold-per-hour totals. See docs/Farming estimates.md.

## Phase 11.2 · Planner refinement

Group repeated runs by route only after scheduling. Retain the original step numbers, local and UTC times, costs, and conditional loot. Separate priced alternatives from ineligible routes and show the first blocking condition. Check access from Wallet and readiness explicitly. No automatic account reads. Added Jade Gate, Zen Daijun, and Jaka Itzel plus editable mining targets. See docs/Farming estimates.md. Check public bid depth across both Jade Runestone routes and both ambergris routes. Missing prices remain unknown.

## Phase 11.3 · Currency farming

Optional Planner conversions reuse Wallet exchange pricing with empty balances and public quotes only. Pool new magic or Karma once per scheduled group, reserve a vendor visit, deduct coin costs and show conversion net separately. Budgets, completion counts and consent reset on reload. Never consume existing berries. Thunderhead Peaks adds a conditional orb route. Fishing samples are personal and optional. See docs/Farming estimates.md for assumptions and tests/test_session_exchange.py for regression coverage.

## Phase 12.1 · Account capabilities

Wallet and Planner link to /wallet/capabilities. GET renders manual equipment choices. POST checks the saved Wallet key or a one-time key on demand. Mounts require unlocks, mastery tracks require progression and the optional character roster requires characters. Each section reports missing permissions or unavailable data independently. Fishing and skiff progress come from masteries. Scan results are informational and stay in the page until cleared or replaced. No new key storage or inventory scan.

Manual equipment selections use the existing /planner/equipment settings shared across keys for the local user. Keep expansion and Living World access, daily completion, bait and current readiness under player control. Check partial permissions, clear results and verify saved equipment in Planner.

## Phase 12.1 · Settings

/settings and /wallet/capabilities share one page. Account checks stay opt-in. Planner defaults (minutes, goal, repeats) use browser storage per origin. Explicit session links override defaults. Equipment keeps the existing local user storage. Settings links to the original controls for API keys, access, play style, inventory protection, currency conversion and daily estimates.

## Phase 12.1.1 · Unified Settings

Settings replaces the Preferences navigation entry. GET /preferences redirects to /settings#play. POST /preferences still saves both play style and interests together. Seven expandable sections share existing account, content, equipment, Planner and inventory storage. The new key field uses Wallet validation and Windows Credential Manager. The separate one-time field never replaces credentials. Bank and Material Storage remain independent per-tab choices. Settings never scans inventory. Use Inventory to review items and edit protection rules after an explicit scan.

## Phase 12.2 · Solo + public events

Settings → Play style → Party adds an optional mixed mode. Activities and Planner use the same reviewed public routes alongside solo options. Solo remains strict. Group and Either keep their existing filters. Easy admits Shadow Behemoth, a Silverwastes chest train and the Planner RIBA route. Medium also allows fort defence, Dragonfall and Drizzlewood with the relevant access. Zen Daijun still requires a group. Never assume a live train, available keys or successful completion. Existing readiness, schedule and pricing checks still apply.

## Phase 13.1 · Farming estimates, first increment

Planner adds three Medium public routes. Auric Basin and Tangled Depths price only the daily gemstone choice and share demand. Lake Doric needs measured loot or a manual gross estimate. Players confirm event availability and include waits. Measured runs are session-only. See docs/Farming estimates.md for sources, sample precedence and limitations. Exclusions now refer to Settings. Release alpha.4 remains on hold.

## Phase 13.1.1 · Scheduled events

Three UTC schedules now constrain Planner. Add preparation separately from waiting. The timeline includes local and UTC times, leave and start countdowns, and manual Joined and Done controls. Automatic replanning is opt-in and keeps the original deadline. Missed and finished routes remain checked as skipped until changed or reloaded. Test the 22:22 UTC two-hour case and shared gemstone demand. Community yield research remains pending.

## Phase 13.1.2 · Shared Planner defaults

Settings and Planner explicitly save duration, goal and repeat runs to the same browser origin using teo.session.defaults.v1. Planning alone never saves. The Dashboard follows duration and goal. Untouched tabs follow storage events. Edited controls, explicit session links, timed plans and manually started sessions offer Use saved defaults instead. Applying saved defaults in Planner starts a new plan. Explicit save or apply clears stale duration and goal query parameters. API keys, readiness, samples and completed routes stay outside this setting. Community farming yields follow in 13.1.3.

## Phase 13.1.3 · Community yields

Planner has two new conditional routes, Kourna fishing and the southern Drizzlewood keeper train. Silverwastes chest farming and Dragonfall now count selected loot components. Full RIBA stays unpriced without player data. See docs/Farming estimates.md for sources, assumptions and demand limits. Manual gross and personal samples supersede defaults. Next simplify Planner and move detailed controls to Advanced Settings before alpha.4.

Kourna fishing readiness is remembered in the current browser tab through navigation and reloads. Unchecking clears it. It remains separate from permanent equipment defaults.

## Phase 13.2 · Quick Planner and Advanced Settings
Planner starts with duration and goal. Progression also asks for a target. Advanced Settings links to /settings/session for temporary options, route checks, conversion and estimate details. Use Session options from a running plan to preserve its form and timers. Apply returns to Planner. Review opens the matching route. Old Planner fragment links remain supported. Kourna readiness keeps its tab lifetime.

## Phase 13.3 · Planner and settings layout
Scout highlights the first scheduled activity and shows the top pick separately when it differs. Reward details expand per route. Advanced Settings remembers open panels in this browser independently of saved choices.

## Alpha.4 pre-release audit · Planner pricing
Direct farming sales and Wintersday Gift conversions use available quantity at the highest buy price. Avoid treating lower-priced orders as demand at the best price. Container values remain estimates.

## Next release after alpha.4 · BUG-003
Phase 14.1 implemented the request to retain the Inventory list and displayed sale suggestions across TEO navigation without rescanning. Navigation clears the DOM but keeps a tab reference to the review. See the roadmap for session scope, privacy safeguards and acceptance checks.

Next release · Add optional character bag scans alongside Bank and Material Storage. Keep each source independently opt-in and respect item protection rules.

## Phase 14.1 · Inventory review
Alpha.4 was published from 66a9de7 and Daniel verified the alpha.3 upgrade. The local process keeps up to eight scans in memory. Tab storage holds a random reference and view preferences. Restore reads current protection rules without a GW2 request. No API key is cached with a review. Clear, source changes and account switches invalidate access. Character bags remain separate future work.
Track activity-specific copyable waypoint codes, multiple route stops, a comprehensive wallet and item currency catalogue, and in-game guides in the roadmap.

## Phase 14.2 · Character inventories and Item Finder
Character bags are opt-in in Inventory. Load character names on request and scan selected characters only. Item Finder includes bound holdings and uses the existing review cache. Selling Suggestions uses unbound quantities across all selected sources and applies each reserve once. No equipped gear or shared slots. Character names and holdings stay in the local review, not browser storage. Reload the roster to add unselected names after navigation.

## Phase 14.3 · Planner travel
Planner cards show starting waypoints with copy buttons or contextual directions. Vendor stops reuse Exchange links. See docs/Planner travel.md. No changes to prices, access checks or scheduling. The comprehensive currency catalogue remains planned for Phase 14.4.

## Phase 14.4 · Currency catalogue

Wallet keeps imported amounts by ID in page memory, separate from manual comparisons. Public GW2 currency metadata refreshes when the catalogue opens, with bundled names and icon URLs as fallback. Inventory filters 13 Living World map items from the current opt-in scan. Exchange pricing remains limited to the existing eight currencies. No additional key permissions.

## Phase 14.4.1 · Map currency guides

Wallet uses a same-tab review token for map totals only. Missing or partial scans keep unknown amounts distinct from zero. One-time imports stay labelled separately. Season 3 and 4 items follow episode order. The catalogue shows yield ranges and existing vendor estimates per box, without adding hypothetical proceeds to wallet balances. Check each item's GW2 Wiki acquisition, contents and currency tables before changing the guide data. Eternal Ice needs a vendor trade and Karma.

## Phase 14.4.2 · Wallet cleanup

Advanced Settings owns API key management and content access. Wallet keeps one-time imports, remembers the catalogue filter and refreshes inventory only on request. The latest saved-key review determines character selections. Conversion totals use whole boxes and show the gold budget separately. Before wider testing, simplify every tab while retaining detailed capabilities and explicit permissions.

## Phase 14.5 · Unified account refresh · Unreleased

Wallet → Refresh account reads saved balances and the explicitly remembered inventory selection, falling back to this tab's eligible sources. Inventory → Remember sources saves source flags and selected character names locally only after a saved-key scan. One-time imports cannot save a selection. Forget saved selection removes the local preference. Changing the saved key clears the preference. Holdings stay in process memory. Wallet and Exchange reuse the same tab's balance ticket for five minutes. Explicit refresh bypasses that reuse. Missing sources are reported independently. Inventory results remain scoped to the current tab.

## Phase 14.5.1 · Background refresh · Unreleased

Explicit Refresh account starts a local job. Wallet, Exchange and Inventory follow the same opaque tab reference. Other pages can be visited while the process runs. The existing four-worker inventory pool limits simultaneous reads. Completed jobs expire after 15 minutes or eviction from the eight-job cache. Account changes invalidate jobs. Progress counts checked sources, including failures, while the final summary counts successes. Do not equate simulated timing with live performance.


## Phase 14.5.1 recovery · Implemented, unreleased

Saved-wallet tests now isolate account-sources.json. Earlier test runs could erase remembered choices. Re-save affected selections once. Inventory restores saved choices without scanning when no current review exists, except on expiry of a one-time review. Verify after tests and restart with both storage sources and nine characters (12 including Wallet).

Before scanning, the Character inventories checkbox follows same-tab navigation. Unsaved roster names must be loaded again. Successful reviews supersede the draft.

## Phase 14.6 · Events and shared waypoints · Unreleased

/events replaces Activities in primary navigation. Keep /activities reachable through Explore activities in Planner and Events. The timer catalogue shares three Planner offsets and requires no account. Treat the first ten minutes after a scheduled start as recent, never as proof of map state. See docs/Event timers.md.

All waypoint actions use the _waypoint.html macro, navigation.css and the delegated navigation.js handler. Pass a short name without the WP suffix and a verified GW2 chat link. Preserve multi-stop route order and distinguish alternate entrances. Reuse this pattern on future pages.

## Phase 14.6.1 · Personalized Events · Unreleased

35 schedules. Filter by type, content and favorites together. My content includes Core plus each manually selected expansion or season. A season filter alone works without its parent expansion checkbox. This is a browsing filter, not an unlock check. Keep search temporary. Save event names, filter choices and the Events copy of content flags only in events.json beside preferences.json. Desktop launch ports vary. Never store account or inventory data here.
