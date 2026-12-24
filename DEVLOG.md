# Commit History

## Commit #1
Date: 2026-07-15

Title:
Initial TEO project foundation

Highlights:
- Project structure
- Vision
- Architecture
- Flask
- First working application

---

## Commit #2

Title:
Refactor Flask application structure

Highlights:
- Jinja templates
- Base template
- CSS support
- Application package finalized
- Template resolution fixed

## Commit #3

### Title

Create initial dashboard experience

### Highlights

- Integrated Bootstrap
- Established TEO visual identity
- Introduced reusable dashboard panels
- Added Recommendation Panel
- Added Festival Panel
- Replaced project status with player-focused content

### Lessons Learned

Bootstrap provides an excellent structural foundation.

TEO's own CSS defines the application's identity.

The dashboard should communicate purpose before functionality.

### Milestone

Implemented the first Knowledge Engine component.

The Festival Engine successfully loads application resources from
`teo/resources/festivals.json`.

This establishes the architectural pattern that future modules will follow.

# Development Log

---

## 2026-07-15

### Commit #4 – Implement Festival Knowledge Engine

Today Scout learned to answer two important questions:

- Is a festival active today?
- If not, which festival comes next?

The Festival dashboard is now driven by Scout's Knowledge Engine instead of placeholder text. Festival and location links now open the Guild Wars 2 Wiki, allowing players to quickly find event details and travel information.

### Reflection

Scout answered his first real question and, for the first time, TEO became driven by knowledge instead of placeholder text.


# DEVLOG

---

## Commit #7 – Introduce Scout Reasoning Engine

**Status:** Complete

### Summary

This milestone introduces Scout's first reasoning engine, establishing the architecture that transforms knowledge into recommendations.

Rather than placing decision-making inside the dashboard or Flask routes, Scout now relies on a dedicated reasoning layer that consumes structured knowledge and returns recommendation objects.

This commit establishes the core pipeline that future recommendation modules (festivals, trading, Wizard's Vault, activities, etc.) will use.

---

### New Components

#### Reasoning Engine

- Added `reasoning/engine.py`
- Introduced a central engine responsible for collecting recommendations from reasoning modules.
- Recommendations are prioritized before being returned to Scout.

#### Fishing Reasoning

- Added `reasoning/fishing.py`
- Implemented the first reasoning module.
- Uses the Daily Catch rotation and fish knowledge to produce today's fishing recommendation.

#### Scout

- Added `reasoning/scout.py`
- Scout now acts as the presentation layer for recommendations instead of making decisions itself.

---

### Knowledge Layer

Standardized the knowledge modules used by the reasoning engine.

Implemented:

- loader.py
- fish_species.py
- fishing_pools.py
- daily_rotation.py

---

### Architecture

Established the first complete reasoning pipeline.


This architecture separates:

- knowledge
- reasoning
- presentation

allowing new recommendation modules to be added without modifying the engine.

---

### Testing

Successfully verified:

- Flask application starts successfully.
- Knowledge loads correctly.
- Daily Catch is read correctly.
- Scout generates a recommendation.
- Recommendation reaches the dashboard.
- Invalid knowledge returns gracefully without crashing.

---

### Technical Cleanup

- Removed temporary debugging output.
- Standardized knowledge loading.
- Improved module separation.

---

## Fishing guide and Scout · Phases 1–4

The searchable guide connects species to example holes, bait, times and waypoints. The dashboard reads dated Daily Catch reports, groups shared vendor limits and shows regional fishing clocks and estimated proceeds.

## Windows desktop · Phase 5

The launcher serves TEO locally, opens the default browser and adds system tray controls. Signed releases provide automatic updates. The alpha.1 release added version and update status indicators.

## 2026-12-21 · Wallet and Exchange · Phases 6–8

- [Phase 6](https://github.com/raznah/TEO/commit/48a8c5d) added wallet imports, optional Windows credential storage, automatic refresh and gold, silver and copper fields.
- [Phase 7](https://github.com/raznah/TEO/commit/ac6f11e) added manual expansion and Living World selections with access-aware filtering.
- [Phase 8](https://github.com/raznah/TEO/commit/954fd1f) introduced Exchange, eight currencies, market estimates, shared spending limits and copyable waypoint links.

[v0.1.0-alpha.2](https://github.com/raznah/TEO/releases/tag/v0.1.0-alpha.2) shipped with TEO.exe and TEO.sig. Daniel confirmed the previous executable updated successfully. The Windows application suite passed 49 tests. Remaining work is tracked in the [roadmap](docs/Future%20Improvements.md).

## Alpha.3 and the alpha.4 candidate

Alpha.3 added currency icons and optional inventory review with item protection. Phases 10–13.3 add Activities, time-based planning, account capabilities and Advanced Settings. The pricing review limited direct sales to the best bid's available quantity. See the [candidate notes](docs/alpha.4.md).

## 2026-12-24 · Phase 14.5 · Unreleased

Added a combined refresh in Wallet, per-source timestamps and partial failure reporting. A saved-key scan can supply an optional local selection for future sessions. Saved-key balances can be reused during same-tab navigation between Wallet and Exchange. Inventory scans still require a user action.

## 2026-12-24 · Phase 14.5.1 · Unreleased

Moved account refresh into the local app, added progress and duplicate prevention, and limited parallel inventory work to four workers. Simulated source reads for two storage locations and nine characters took 32.5 seconds sequentially and 10.5 seconds with four workers. This excludes real API latency, price lookup and rendering. Validate on Windows before release.


## Phase 14.5.1 recovery · Implemented, unreleased

Saved-wallet tests now isolate account-sources.json. Earlier test runs could erase remembered choices. Re-save affected selections once. Inventory restores saved choices without scanning when no current review exists, except on expiry of a one-time review. Verify after tests and restart with both storage sources and nine characters (12 including Wallet).

## 2026-12-24 · Phase 14.6 · Unreleased

Added a local-time Events schedule for 13 core world bosses and four Heart of Thorns metas. Search by map, waypoint or event. Retained the original activity browser. Unified the Daily Catch waypoint action across Fishing, Dashboard, Planner, Wallet, Exchange and Events. Tested rollover and clipboard fallback with a simulated browser clock.

## 2026-12-24 · Phase 14.6.1 · Unreleased

Added 18 meta schedules, favorites and content filters. Checked the Oil Floes favorite across two app instances on different local ports and two viewport widths. Recent and upcoming entries share one favorite. Search and reset leave favorites intact.
