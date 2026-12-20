"""Read or replace a manually confirmed UTC snapshot of Daily Catch."""
import argparse
import os
import sys
from pathlib import Path
import json
from datetime import datetime, timezone
from tempfile import NamedTemporaryFile

from teo.knowledge.loader import RESOURCES, load_json
from teo.knowledge.fish_species import get_fish_species
from teo.knowledge.daily_catch import get_daily_catch


def utc_today():
    return datetime.now(timezone.utc).date().isoformat()


def load_daily_rotation():
    if getattr(sys, "frozen", False) and "LOCALAPPDATA" in os.environ:
        path = Path(os.environ["LOCALAPPDATA"]) / "TEO" / "daily_rotation.json"
        return json.loads(path.read_text(encoding="utf-8-sig"))
    return load_json("daily_rotation.json")


def get_daily_rotation():
    try:
        data = load_daily_rotation()
    except (OSError, ValueError):
        return None
    if (isinstance(data, dict) and data.get("date") == utc_today()
            and isinstance(data.get("routes"), dict)):
        return data
    return None


def eligible_for(fish, route):
    return bool(fish and fish.get("daily_catch_eligible") is True
                and route in fish.get("exchange_routes", []))


def main():
    parser = argparse.ArgumentParser(description="Replace the full UTC snapshot. Omitted routes are cleared.")
    parser.add_argument("entries", nargs="*", metavar="route=fish_id")
    parser.add_argument("--clear", action="store_true")
    args = parser.parse_args()
    if args.clear == bool(args.entries):
        parser.error("Provide confirmed entries or --clear.")
    routes = {r["route_id"]: {"required_fish_id": ""} for r in get_daily_catch()["routes"]}
    species = {f["fish_id"]: f for f in get_fish_species()}
    for entry in args.entries:
        route, _, key = entry.partition("=")
        if route not in routes or not eligible_for(species.get(key), route):
            parser.error(f"Unsupported catch or route: {entry}")
        if routes[route]["required_fish_id"]:
            parser.error(f"Duplicate route: {route}")
        routes[route]["required_fish_id"] = key
    now = datetime.now(timezone.utc)
    snapshot = {
        "metadata": {"source": "Manual Entry", "last_updated": now.isoformat()},
        "date": "" if args.clear else now.date().isoformat(),
        "routes": routes,
    }
    target = RESOURCES / "daily_rotation.json"
    with NamedTemporaryFile("w", dir=RESOURCES, delete=False, encoding="utf-8") as tmp:
        json.dump(snapshot, tmp, indent=4)
        tmp.write("\n")
    Path(tmp.name).replace(target)
    print("Snapshot replaced.", snapshot["date"] or "Cleared.")


if __name__ == "__main__":
    main()
