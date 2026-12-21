# TEO project memory

## Project overview

Daniel's Tyrian Economic Optimizer helps Guild Wars 2 players choose profitable activities. The README describes a desktop goal. The current implementation is a Flask dashboard.

## Technology stack

Python, Flask, Jinja, Bootstrap 5.3.7 via jsDelivr, custom CSS and local JSON. `requirements.txt` lists Flask without a version pin.

## Current architecture

`app.py` calls the factory in `teo/__init__.py`. The main Blueprint gathers festival data, Daily Catch information and Scout's recommendation. Fishing logic looks up the rotation's fish ID, the engine ranks candidates by priority and Scout formats the top result or a fallback.

## Directory structure

- `teo/` contains routes, `knowledge/`, `reasoning/`, `resources/`, `templates/` and `static/`. Local `modules/`, `services/` and `utils/` are empty.
- `docs/`, `README.md` and `DEVLOG.md` cover design, vision and milestones. `branding/` includes Scout artwork folders.
- `data/` has imports, exports and samples. `logs/` is ignored. `database/` contains empty Python stubs and `config.py` is empty.

## Existing features

The dashboard shows Scout's advice and an active festival or upcoming countdown with Wiki links. Knowledge helpers look up fish and pools by ID.

## Implemented Flask routes

- GET `/` → `main.index` renders `index.html` extending `base.html`.
- GET `/fishing` → `main.fishing` renders the searchable species guide from `fish_species.json`.
- GET `/static/<path:filename>` serves Flask assets. Activities and Planner are placeholder links.

## Data sources and integrations

Local JSON supplies festivals, Daily Catch routes, manual rotation, species, pools and geography. Species metadata cites the GW2 Wiki. GET /market/fishing uses the public GW2 commerce prices endpoint for 96347 and 95673. Bid quotes are cached in memory for five minutes. The 24 guide records have example holes and maps. Vendor eligibility uses the GW2 Wiki Daily Catch lists, independently of catch locations.

## Development environment

Windows PowerShell in `C:\TEO`. Local read and write access confirmed. The existing virtual environment has Python 3.13.14 and Flask 3.1.3. Run `.\.venv\Scripts\python.exe app.py` for local debug mode.

## Current development branch

`fishing-knowledge-update` tracks `origin/fishing-knowledge-update` at inspection. Repository https://github.com/raznah/TEO. Daniel handles commits and pushes manually.

## Completed work

The Flask foundation, festival logic and Scout reasoning pipeline are in place.

## Work in progress

Fishing knowledge and functionality. The Fishing guide uses the shared layout and species loader. Eligibility does not establish today’s catch.

## Known issues

- Wiki reports can lag game updates. Only catalogued species have guide links and manual overrides.
- Scout loads GET `/daily-catch` asynchronously. The visible dashboard polls every three minutes. The per-user cache at ~/.teo/daily-catch-v1.json lasts 15 minutes for current reports or 3 minutes otherwise and expires at UTC midnight.
- `activities.json`, `currencies.json` and `fish.json` are empty. Species lookups use `fish_species.json`. Run `python -m unittest discover -s tests` for guide tests.

## Pending tasks

The development log calls for completing species coverage, resolving pool references and showing location, bait, time and preparation. Later milestones include a knowledge importer, trading, festival reasoning and market analysis.

## Important architectural decisions

Keep resource access in knowledge modules and ranking in reasoning modules. Use reusable, question-focused panels. The SQLite design in `docs/Architecture.md` remains unimplemented.

## Daily Catch maintenance

Current manual entries override Wiki results per vendor. Clearing them restores automatic retrieval. Verify in game or check the UTC date on https://wiki.guildwars2.com/wiki/Daily_Catch. Run `python -m teo.knowledge.daily_rotation ROUTE=FISH_ID` with all known supported entries together, separated by spaces. Use IDs from fish_species.json and its exchange_routes. Each run replaces the entire tracked daily_rotation.json. Keep personal snapshots out of commits. Use `python -m teo.knowledge.daily_rotation --clear` after game updates. Scout groups shared limits and ranks by ambergris, without tracking completed trades.

## Windows desktop

Build-TEO.ps1 uses a separate build venv. See desktop/README.md for signing, release tags, recovery and desktop settings. Treat the encrypted private key and password as secrets. Never publish without Daniel's approval. Desktop instances use Waitress on 127.0.0.1 and %LOCALAPPDATA%/TEO. The normal Flask development workflow remains available.

## Wallet

GET /wallet supports manual balances and one-time or saved Account + Wallet access. After verification, Save & import stores the key in Windows Credential Manager under TEO/GuildWars2/Wallet. Opening Wallet refreshes it. Forget key removes the credential. Never log the key. Balances are not persisted. Compare Karma, Volatile Magic or Unbound Magic. Public bids refresh every five minutes. Check wallet_yields.json against the linked community drop tables when updating. Ranking assumes separate budgets, 15% fees and no market depth. Daily purchases are manual. Phase 7 uses independent manual expansion and season selections saved in browser localStorage across imports. Never infer ownership from account flags or balances. Season checks assume all episodes.

## Last development session

2026-12-21 — Added the wallet comparison to the development branch for local testing. Live authenticated import still needs a local check.

2026-12-20 — Prepared v0.1.0-alpha.1 with browser-local greetings and a desktop version and updater footer. The original alpha is published. Test the upgrade using the original launcher after the second pre-release goes live.

2026-12-20 — Prepared the v0.1.0-alpha Windows launcher and signed GitHub Releases updater. Daniel confirmed the Windows alpha works. Build files and the signing key use %USERPROFILE%\TEO-Build to avoid Store Python redirection. A two-version release test remains pending.

2026-12-20 — Added four guide species, starting and vendor waypoints, regional clocks, Wiki search fallback, and estimated instant-sale proceeds. Only selected trades count. Estimate uses 85% of highest bids before costs, ignoring order depth and fee rounding. Starting waypoints are travel suggestions, not exact fishing nodes. See https://wiki.guildwars2.com/wiki/Day_and_night and https://wiki.guildwars2.com/wiki/Trading_Post.

2026-12-20 — Added four Wiki vendor tables, UTC filtering, cache, source timestamps, shared-trade ranking and offline fallback. Browser-verified current cell formats. Live Python access confirmed.

2026-12-20 — Reviewed fishing records, linked pool examples, gated manual entries by UTC and linked Scout to the selected fish.

2026-12-20 — Adapted the Fishing prototype into a searchable guide with a navigation link and route tests.

2026-12-20 — Inspected the repository, established development instructions and memory, and removed the verified write test. Python syntax checks passed and Flask's test client returned HTTP 200 for `/`. Application code was unchanged.

## Recommended next steps

1. Check expansion ownership before filtering activities. Track Living World unlocks separately.
2. Extend the local guide to cover fish currently shown only in Wiki reports.
3. Investigate reliable same-day update detection.

## Phase 8 · Currency exchange
/exchange uses the Wallet blueprint protections, saved credentials and browser content selections. Prices include instant-buy costs for blood promotion. Heavy Crafting Bags assume three equally likely tier 6 drops. Trade Contracts, Geodes and Bandit Crests require manual gross loot estimates in copper. Zero means unknown. Never infer content from balances. Combined plans try each first trade, then fill by return on coin cost with a common gold reserve and currency balances. No reinvestment or optimality guarantee. Before publishing, verify vendor prices, trading volumes, access and desktop startup. Git pushes alone do not distribute signed builds.
