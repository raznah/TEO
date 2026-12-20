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
- GET `/static/<path:filename>` serves Flask assets. Activities and Planner are placeholder links.

## Data sources and integrations

Local JSON supplies festivals, Daily Catch routes, manual rotation, species, pools and geography. Species metadata cites the GW2 Wiki. No live GW2 API client or database connection was found. Game data was not independently verified this session.

## Development environment

Windows PowerShell in `C:\TEO`. Local read and write access confirmed. The existing virtual environment has Python 3.13.14 and Flask 3.1.3. Run `.\.venv\Scripts\python.exe app.py` for local debug mode.

## Current development branch

`fishing-knowledge-update` tracks `origin/fishing-knowledge-update` at inspection. Repository https://github.com/raznah/TEO. Daniel handles commits and pushes manually.

## Completed work

The Flask foundation, festival logic and Scout reasoning pipeline are in place. Latest inspected commit `7551e17` updated fish species knowledge.

## Work in progress

Fishing knowledge and functionality. Daniel reports a separate `TEO-Fishing.html` prototype outside this checkout awaiting integration. Its contents and location have not been inspected.

## Known issues

- Scout reads only `janthir_syntri` from an undated manual rotation. The displayed catch may be stale.
- The dashboard receives `daily_catch` but does not render it. No fishing page or dedicated fishing route exists.
- `activities.json`, `currencies.json` and `fish.json` are empty. Species lookups use `fish_species.json`. No automated test suite was found.

## Pending tasks

The development log calls for completing species coverage, resolving pool references and showing location, bait, time and preparation. Later milestones include a knowledge importer, trading, festival reasoning and market analysis.

## Important architectural decisions

Keep resource access in knowledge modules and ranking in reasoning modules. Use reusable, question-focused panels. The SQLite design in `docs/Architecture.md` remains unimplemented.

## Last development session

2026-12-20 — Inspected the repository, established development instructions and memory, and removed the verified write test. Python syntax checks passed and Flask's test client returned HTTP 200 for `/`. Application code was unchanged.

## Recommended next steps

1. Inspect Daniel's prototype and map its fields to existing knowledge records.
2. Verify rotation freshness and fish-to-pool mappings against official sources. Test missing and stale data.
3. Integrate the fishing view using the shared layout and regression-test both pages.
