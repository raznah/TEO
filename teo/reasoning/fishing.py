"""Rank supported exchanges by ambergris, keeping one per shared limit."""
from teo.knowledge.daily_rotation import eligible_for, get_daily_rotation
from teo.knowledge.daily_catch import get_daily_catch
from teo.knowledge.fish_species import get_fish_species


def get_fishing_recommendations():
    rotation = get_daily_rotation()
    if not rotation:
        return []
    species = {f["fish_id"]: f for f in get_fish_species()}
    best = {}
    for route in get_daily_catch()["routes"]:
        key = route["route_id"]
        entry = rotation["routes"].get(key)
        fish_id = entry.get("required_fish_id") if isinstance(entry, dict) else None
        fish = species.get(fish_id) if isinstance(fish_id, str) else None
        if not eligible_for(fish, key):
            continue
        group = route["exchange_group"]
        amount = 2 if key == "janthir_syntri" and fish["rarity"] == "Exotic" else 1
        if group in best and best[group]["amount"] >= amount:
            continue
        best[group] = {
            "title": "Daily Catch",
            "priority": 100 + amount - 1,
            "activity": "Fishing",
            "target": fish["name"],
            "location": route["location"],
            "amount": amount,
            "reason": "Manual UTC entry",
            "knowledge": fish,
            "preparation": ["Equip the recommended bait.", "Equip your best lure.",
                            "Use fishing food.", "Fish from your skiff.",
                            "Build Fishing Party stacks.",
                            "Complete the Fishing and Skiff mastery tracks."],
        }
    return sorted(best.values(), key=lambda item: -item["amount"])


def get_fishing_recommendation():
    return next(iter(get_fishing_recommendations()), None)
