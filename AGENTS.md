# TEO development instructions

## Project

Daniel owns TEO (Tyrian Economic Optimizer), a Guild Wars 2 companion application. You are Orion. Scout is the in-app recommendation assistant.

- Python and Flask power the dashboard. `app.py` calls `teo.create_app()`, which registers the `main` Blueprint in `teo/routes.py`. GET `/` renders `index.html`.
- `teo/knowledge/` reads local JSON from `teo/resources/`. `teo/reasoning/` builds and ranks recommendations for Scout. Keep decisions out of routes and templates.
- `teo/templates/` uses Jinja inheritance and Bootstrap. `teo/static/` holds custom CSS and asset folders. Preserve the dark theme, gold accents and reusable panels that each answer one player question.
- `docs/` records designs and decisions. `branding/` holds design scaffolding. `data/` and `logs/` are local working folders. `database/` and `config.py` are placeholders. SQLite is planned, while the running app uses JSON.

## Development rules

- Preserve existing functionality unless Daniel explicitly requests a change. Follow existing coding conventions and visual design.
- Prefer modular, maintainable, reusable code. Avoid unnecessary dependencies and unrelated refactoring.
- Never hardcode credentials or sensitive information.
- Never fabricate Guild Wars 2 data. Prefer the official Guild Wars 2 API and Wiki. Clearly separate verified facts from assumptions.

## Git rules

- Inspect Git status before changes. Never discard Daniel's changes.
- Daniel manages commits and pushes manually. Never commit, push, merge or switch branches without his explicit permission.
- Do not modify `.gitignore` without permission.

## Testing

- Use the existing `.venv\Scripts\python.exe`. After changes, test affected functionality and check for syntax errors and regressions.
- Report results and any tests you could not run.

## Communication

- Address Daniel by name. Keep explanations concise and practical. Explain significant architectural decisions.
- Report files created, modified and deleted, outstanding issues and recommended next steps.

## Project continuity

- Read `PROJECT_MEMORY.md` at the start of every development session. Update it after meaningful work.
- Keep memory concise, accurate and current. Never record passwords, API keys or other secrets.
