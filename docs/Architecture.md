# TEO architecture

This describes the alpha.4 candidate. The Flask app serves both the development server and the packaged Windows launcher.

## Entry points

- `app.py` starts the local development server. `teo.create_app()` registers the main, wallet and exchange blueprints.
- `desktop/launcher.py` runs Waitress on an available port on 127.0.0.1, opens the browser and manages the tray. It adds `GET /desktop/update-status` for the installed version and updater status.
- The [desktop guide](../desktop/README.md) covers signing, deployment and recovery. A branch push changes source code. Desktop distribution requires a published release with a matching executable and signature.

## Request flow

| Endpoint | Responsibility |
| --- | --- |
| `GET /` | Render the dashboard and festival information. |
| `GET /daily-catch` | Refresh the Daily Catch panel from dated reports and manual overrides. |
| `GET /market/fishing` | Return fishing reward quotes. |
| `GET /fishing` | Render the species, fishing pool and waypoint guide. |
| `GET /wallet`, `GET /exchange` | Render two views of the shared wallet form. |
| `/settings` | Account checks, preferences, content access and session defaults. |
| `/activities` | Personalized activity catalogue. |
| `/planner`, `/settings/session` | Shared form. POST to Planner evaluates routes, event windows and optional conversions. |
| `/wallet/inventory` | Explicit scans and item protection rules. |
| `POST /wallet/import`, `POST /wallet/connect` | Read balances once or validate and save a key. |
| `POST /wallet/refresh`, `POST /wallet/forget` | Reuse or remove the saved credential. |
| `POST /wallet/plan` | Validate input and return an HTML comparison or combined Exchange plan. |

Routes validate requests and coordinate the work. Knowledge modules read resources and fetch external data. Reasoning modules evaluate options. Jinja templates, CSS and JavaScript display the results and handle interaction. Keep each panel focused on one player question, and show costs, assumptions and alternatives.

## Data ownership

| Data | Source and lifetime |
| --- | --- |
| Species, pools, waypoints, festivals and yield assumptions | JSON files under `teo/resources/`. SQLite remains a design option. The running app requires no database setup. |
| Daily Catch | GW2 Wiki reports with a local cache. Current UTC manual overrides take precedence per vendor. |
| Market quotes | Public GW2 commerce prices cached in process. Wallet quotes normally refresh after five minutes. |
| Wallet balances | Manual input or the authenticated GW2 wallet endpoint. The app does not persist balances. |
| Saved API key | Windows Credential Manager under `TEO/GuildWars2/Wallet`. The app sends the key to ArenaNet using an authorization header. Never log credentials. |
| Content access | Browser local storage under `teo.wallet.content.v1`. The origin includes the port, which may change between desktop launches. Choices are shared across imports at the same origin. |

Wallet and Exchange routes require loopback access. Wallet POST requests also check the origin, JSON content type and custom request header. Responses disable caching.

## How Scout compares options

Fishing separates vendor eligibility from current reports and accounts for shared trade limits. Guide locations and starting waypoints are examples. They do not guarantee a catch.

Wallet compares individual options against the same available gold. Exchange adds a combined plan. It subtracts the reserve, tries each profitable starting trade, then prioritizes trades by return on coin cost. It tracks remaining coins and currencies, including the Karma shared between crates and gifts. It never reinvests estimated proceeds. This heuristic does not guarantee a global optimum.

Scenarios use a 15% selling fee and account for vendor costs or purchased inputs. Missing quotes and unknown loot values exclude a route from the plan. Players select content manually. A selected season assumes all its episodes. Balances never determine ownership.

## Development principles

Keep game facts in the knowledge layer, calculations in reasoning and presentation in templates. Prefer reusable components, explain recommendations and distinguish measured data from assumptions. Add regression tests when changing shared budgets, access filters, credential handling or fallbacks.
