"""Combine current vendor reports and manual overrides, then rank exchanges."""
from teo.knowledge.daily_rotation import eligible_for, get_daily_rotation
from teo.knowledge.daily_catch import get_daily_catch
from teo.knowledge.fish_species import get_fish_species
from teo.knowledge.fishing_pools import get_fishing_pools


def manual_details(fish, pools):
    timing = fish["time"]
    time = {"any": "Any time", "dusk_dawn": "Dusk or dawn"}.get(
        timing["available"], timing["available"].title())
    if timing.get("higher_chance"):
        time += " · Higher chance during " + timing["higher_chance"]
    return {
        "name": fish["name"], "rarity": fish["rarity"],
        "region": ", ".join(m.replace("_", " ").title() for m in fish["map_ids"]),
        "hole": " or ".join(pools.get(k, k) for k in fish["fishing_hole_ids"]),
        "bait": " or ".join(k.replace("_", " ").title() for k in fish["favored_bait_ids"]),
        "time": time,
    }


def exchanges(reports=None):
    snapshot = get_daily_rotation() or {}
    species = {f["fish_id"]: f for f in get_fish_species()}
    names = {f["name"].casefold(): f for f in species.values()}
    pools = {p["pool_id"]: p["display_name"] for p in get_fishing_pools()}
    offers = []
    for route in get_daily_catch()["routes"]:
        key = route["route_id"]
        entry = snapshot.get("routes", {}).get(key)
        fish_id = entry.get("required_fish_id") if isinstance(entry, dict) else None
        fish = species.get(fish_id) if isinstance(fish_id, str) else None
        manual = eligible_for(fish, key)
        if manual:
            details = manual_details(fish, pools)
        else:
            details = (reports or {}).get(key)
            if not details:
                continue
            fish = names.get(details["name"].casefold())
            if fish and (not eligible_for(fish, key) or fish["rarity"] != details["rarity"]):
                continue
        rarity = details["rarity"]
        amount = 2 if key == "janthir_syntri" and rarity == "Exotic" else 1
        if rarity == "Masterwork":
            amount, reward = 0, "1 Flawless Fish Fillet"
        else:
            reward = f"{amount} Chunk{'s' if amount > 1 else ''} of Ancient Ambergris"
        offers.append({
            "title": "Daily Catch", "priority": 99 + amount, "activity": "Fishing",
            "route": key, "target": details["name"], "location": route["location"],
            "amount": amount, "reward": reward, "details": details,
            "reason": "Manual" if manual else "GW2 Wiki",
            "updated": (snapshot.get("metadata") or {}).get("last_updated", "") if manual else "",
            "knowledge": fish, "group": route["exchange_group"],
            "preparation": ["Equip the recommended bait.", "Equip your best lure.",
                            "Use fishing food.", "Fish from your skiff.",
                            "Build Fishing Party stacks.",
                            "Complete the Fishing and Skiff mastery tracks."],
        })
    return sorted(offers, key=lambda offer: -offer["priority"])


def get_fishing_recommendations(offers=None):
    best = {}
    for item in exchanges() if offers is None else offers:
        best.setdefault(item["group"], item)
    return list(best.values())


def get_fishing_recommendation():
    return next(iter(get_fishing_recommendations()), None)
