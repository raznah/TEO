# Open issues and roadmap

Baseline for [v0.1.0-alpha.2](https://github.com/raznah/TEO/releases/tag/v0.1.0-alpha.2). See [development history](../DEVLOG.md) for shipped features.

## Next release

- **BUG-001 · Dashboard navigation.** Exchange appears below Wallet on the home page. In `teo/templates/base.html`, give Exchange a separate navigation list item. Check that Dashboard, Fishing, Wallet, Exchange, Activities and Planner line up on desktop and that the collapsed menu still works.
- Verify that manually selected expansions and seasons survive desktop restarts when the local server changes port. Preserve manual control and provide a clear reset.

## Account and economy

- Offer separate opt-ins for bank and material storage, both off by default. Keep wallet-only access usable. Explain additional permissions before reading either source and recommend sellable holdings by estimated net proceeds. Never sell items automatically.
- Improve estimates for Trade Contracts, Geodes and Bandit Crests with verified drop samples. Show sample sizes and retain manual estimates.
- Evaluate market depth and fee rounding. Compare the combined spending heuristic with small exhaustive test cases.
- Extend content-aware recommendations to future activities. Activities and Planner remain placeholders.

## Fishing and festivals

- Expand species and pool coverage. Review reports after game updates and improve same-day change detection.
- Verify festival schedules each year. Add official event descriptions and duration where supported.

## Other ideas

- Consider a discreet, optional donation link to an external payment page.
- Evaluate a knowledge importer, richer festival recommendations, Scout artwork and route planning.
- Replace diagnostic prints with logging that excludes credentials. Extend type hints and test coverage.
