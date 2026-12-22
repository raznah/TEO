# Tyrian Economic Optimizer (TEO)

TEO is a Windows companion for Guild Wars 2. Tell Scout how long you can play and what you want to achieve. Scout suggests a schedule with setup time, event waits and estimated rewards. You play and make all trades in game.

## Plan your first session

1. In **Advanced Settings**, select your expansions, Living World seasons, play style and maximum difficulty. Save the equipment you usually have.
2. Open **Planner**, choose a duration and goal, then select **Plan my session**. Profit compares priced routes. Balanced also considers your interests and variety.
3. Start with the first scheduled activity. Expand **Reward details** to inspect assumptions. Use **Session options** to confirm temporary access, adjust costs or enable currency conversions.

These instructions cover the alpha.4 candidate. Earlier builds may have fewer pages.

## Run TEO on Windows

1. Download **TEO.exe** from the newest published [TEO release](https://github.com/raznah/TEO/releases).
2. Run the executable. TEO opens a local dashboard in your default browser. Python is bundled.
3. Use the system tray to reopen TEO, check for updates, restart or exit. Closing the browser tab leaves TEO running.

Keep the original launcher. It verifies signed releases and starts the newer version on restart. Only the executable is needed for a first download. See [all releases](https://github.com/raznah/TEO/releases) and the [desktop guide](desktop/README.md) for update and recovery details.

## Choose a task

| Page | What you can do |
| --- | --- |
| Dashboard | Check Daily Catch offers, fishing times, estimated sale proceeds and festivals. |
| Fishing | Search the guide by species, map or bait. Check fishing holes, time windows and starting waypoints. |
| Activities | Browse eligible picks and cycle through alternatives. |
| Planner | Build an itinerary and mark completed routes or replace a route and all its repeats. |
| Advanced Settings | Manage account checks, content, equipment, interests and Planner defaults. |
| Inventory | Review selected sources and protect items before asking for sale suggestions. |
| Wallet | Enter balances, import them once or save a key for automatic refresh. Select expansions and Living World seasons manually. |
| Exchange | Compare eight currencies, set a gold reserve and review a combined spending plan with vendor directions. |

Exchange covers Karma, Volatile Magic, Unbound Magic, Laurels, Spirit Shards, Trade Contracts, Geodes and Bandit Crests. Enter your own average gross loot in copper for crates and chests that need an estimate. A zero estimate leaves that route unpriced.

Scout uses market quotes and estimated yields. The plan reserves gold and avoids spending the same balance twice. Actual proceeds depend on drops, prices and available orders. Other combinations can earn more.

## Account access and privacy

Manual planning works without a key. To save an [ArenaNet key](https://account.arena.net/applications), enable **Account, Wallet and Inventories**. TEO checks permissions before replacing the key in Windows Credential Manager. Existing wallet-only keys can refresh balances. Optional checks use Unlocks for mounts, Progression for masteries and Characters for the roster.

A one-time import leaves the saved key unchanged. An inventory scan with a blank key uses the saved key. Forgetting the saved key removes the local copy. Revoke it separately on ArenaNet.

**Bank** and **Material Storage** start off. Select either or both and explicitly start a scan. The tab remembers your choices across refreshes. Protect all or reserve a minimum quantity across selected sources before reviewing sales. Protection rules apply by item ID across accounts under this Windows user. Scout does not include stored items in farming income.

## Run from source

Use Python 3.13 and PowerShell from the repository root. Skip the first command if you already have a virtual environment.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe app.py
```

Open [the local dashboard](http://127.0.0.1:5000/). The development server runs in debug mode. For the packaged Windows app, follow the [build and signing instructions](desktop/README.md).

To run the desktop tests in the same environment, install the additional dependencies first.

```powershell
.\.venv\Scripts\python.exe -m pip install -r desktop/requirements.txt
.\.venv\Scripts\python.exe -m unittest desktop.test_desktop
```

## Development roadmap

See the [roadmap](docs/Future%20Improvements.md), [farming assumptions](docs/Farming%20estimates.md) and [alpha.4 release notes](docs/alpha.4.md).

## Project documentation

- [Architecture and data flow](docs/Architecture.md)
- [Development history](DEVLOG.md)
- [Project memory](PROJECT_MEMORY.md)
