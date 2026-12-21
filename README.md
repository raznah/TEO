# Tyrian Economic Optimizer (TEO)

TEO is a Windows companion for Guild Wars 2. Scout helps you decide where to fish, which daily trades to make and how to turn spare currencies into gold. You make the trades in game.

## Development preview · Phase 9

This checkout adds Inventory review from Wallet and Exchange. The published alpha.2 executable still uses the earlier Wallet flow.

For **Save & import** in this checkout, create an [ArenaNet API key](https://account.arena.net/applications) with **Account, Wallet and Inventories**. The app checks the permissions before replacing the saved credential. Existing wallet-only keys still refresh balances. You can also use Import once with Account and Wallet or scan once with Account and Inventories.

Both Bank and Material Storage start off. Select sources and scan, then protect items before asking for suggestions. A blank inventory key uses the saved credential, even if a different wallet was imported once. Protect all and minimum quantities apply across selected sources. Rules are stored locally by item ID for all accounts under the same Windows user. No items are sold automatically.

## Run TEO on Windows

1. Download **TEO.exe** from [v0.1.0-alpha.2](https://github.com/raznah/TEO/releases/tag/v0.1.0-alpha.2), the current public pre-release.
2. Run the executable. TEO opens a local dashboard in your default browser. Python is bundled.
3. Use the system tray to reopen TEO, check for updates, restart or exit. Closing the browser tab leaves TEO running.

Keep the original launcher. It verifies signed releases and starts the newer version on restart. Only the executable is needed for a first download. See [all releases](https://github.com/raznah/TEO/releases) and the [desktop guide](desktop/README.md) for update and recovery details.

## Choose a task

| Page | What you can do |
| --- | --- |
| Dashboard | Check Daily Catch offers, fishing times, estimated sale proceeds and festivals. |
| Fishing | Search the guide by species, map or bait. Check fishing holes, time windows and starting waypoints. |
| Wallet | Enter balances, import them once or save a key for automatic refresh. Select expansions and Living World seasons manually. |
| Exchange | Compare eight currencies, set a gold reserve and review a combined spending plan with vendor directions. |

Exchange covers Karma, Volatile Magic, Unbound Magic, Laurels, Spirit Shards, Trade Contracts, Geodes and Bandit Crests. Enter your own average gross loot in copper for crates and chests that need an estimate. A zero estimate leaves that route unpriced.

Scout uses market quotes and estimated yields. The plan reserves gold and avoids spending the same balance twice. Actual proceeds depend on drops, prices and available orders. Other combinations can earn more.

## Account access and privacy in alpha.2

No account key is required for manual entry. For automatic balances, create an [ArenaNet API key](https://account.arena.net/applications) with Account and Wallet access. **Import once** leaves the saved key unchanged. **Save & import** stores a validated key in Windows Credential Manager for the current Windows user.

**Clear balances** clears the form. **Forget key** removes the local credential. To revoke the key, use ArenaNet's account page. TEO does not read bank or material storage. Content selections are saved for the browser origin and shared across imports. Check them after switching accounts or restarting the desktop app.

## Run from source

Use Python 3.13 and PowerShell from the repository root. Skip the first command if you already have a virtual environment.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe app.py
```

Open [the local dashboard](http://127.0.0.1:5000/). The development server runs in debug mode. For the packaged Windows app, follow the [build and signing instructions](desktop/README.md).

## Development roadmap

Scout's next goal is to answer “What can I do with the time I have today?” The [Phase 9–12 roadmap](docs/Future%20Improvements.md) covers optional bank and material storage analysis, activity preferences, time-based session planning and player feedback. These features are planned for future releases.

## Project documentation

- [Architecture and data flow](docs/Architecture.md)
- [Development history](DEVLOG.md)
- [Project memory](PROJECT_MEMORY.md)
