"""One affordable shopping list. All coin amounts are integer copper."""
from teo.knowledge.wallet import CURRENCIES
from teo.reasoning.wallet import plan

STARTS = {
    "istan": ("Chalon Docks", "[&BAkLAAA=]"),
    "fen": ("Soulkeeper’s Airship", "[&BEsJAAA=]"),
    "ember": ("Castaway Circus", "[&BHgJAAA=]"),
    "karma": ("Crown Pavilion", "[&BCwDAAA=]"),
    "laurels": ("Trader’s Forum", "[&BBAEAAA=]"),
    "shards": ("Trader’s Forum", "[&BBAEAAA=]"),
    "contracts": ("Amnoon", "[&BLsKAAA=]"),
    "geodes": ("Dry Top Entry", "[&BIAHAAA=]"),
    "crests": ("Camp Resolve", "[&BH8HAAA=]"),
}
T6 = ("24358", "24351", "24277", "24357", "24289", "24300", "24283", "24295")


def allocate(rows, balances, gold):
    # Greedy by net per coin committed. Never reinvest or spend one balance twice.
    order = sorted((r for r in rows if (r["net"] or 0) > 0),
                   key=lambda r: (not r["cost"], r["net"] / max(1, r["cost"])), reverse=True)
    def fill(sequence):
        return spend(sequence, balances.copy(), gold)

    # Try each route first as well, so the plan cannot lose to a single affordable offer.
    return max([fill(order)] + [fill([first] + [r for r in order if r is not first])
                                for first in order[1:]],
               key=lambda result: sum(p["net"] for p in result[0]))


def spend(order, remaining, gold):
    picks = []
    for row in order:
        key = row["key"]
        count = row["qty"]
        if row.get("tiered"):
            tier_cost = count = 0
            for index in range(remaining["gifts"], 100):
                price = 700 + 350 * (index // 10)
                if price + tier_cost > remaining[key]:
                    break
                tier_cost += price
                count += 1
        else:
            count = min(count, remaining[key] // row["price"])
        if row["fee"]:
            count = min(count, gold // row["fee"])
        if key == "contracts":
            count = min(count, remaining["karma"] // 630)
            remaining["karma"] -= count * 630
        if not count:
            continue
        spent = tier_cost if row.get("tiered") else count * row["price"]
        remaining[key] -= spent
        cost = count * row["fee"]
        gold -= cost
        picks.append(dict(row=row, qty=count, spend=spent, cost=cost,
                          net=row["net"] * count // row["qty"]))
    return picks, gold


def exchange(data, bids, festival):
    focus = data["focus"]
    base = plan(data, bids, festival, data["gifts"], data["agents"], data["reserve"], focus)
    gold = base["spendable"]
    rows, locked = base["options"], base["restricted"]
    for row in rows + locked:
        zone = row["zone"] or "karma"
        key, price, fee = {"istan": ("volatile", 250, 10000), "fen": ("unbound", 500, 10000),
                           "ember": ("unbound", 1250, 4000), "karma": ("karma", 1, 0)}[zone]
        row.update(key=key, price=price, fee=fee, tiered=key == "karma", start=STARTS[zone])

    def add(key, title, vendor, price, fee, gross, how, wiki):
        if focus not in ("all", CURRENCIES[key]):
            return
        qty = data[key] // price
        if fee:
            qty = min(qty, gold // fee)
        if key == "contracts":
            qty = min(qty, data["karma"] // 630)
        gain = None if gross is None else gross * 85 - fee * 100000
        net = None if gain is None else qty * gain // 100000
        blocked = key == "contracts" and "PathOfFire" not in data["access"]
        status = ("Enter loot estimate" if gross is None and key in ("geodes","crests","contracts")
                  else "Missing market prices" if net is None else "Insufficient funds" if not qty
                  else "Hold" if net <= 0 else "Profitable estimate")
        (locked if blocked else rows).append(dict(
            key=key, title=title, currency=CURRENCIES[key], start=STARTS[key], vendor=vendor,
            how=how, price=price, fee=fee, qty=qty, spend=qty*price, cost=qty*fee,
            link="https://wiki.guildwars2.com/wiki/" + wiki, status=status,
            requires="Path of Fire" if key == "contracts" else None,
            net=net, unit=None if gain is None else gain // 100000))

    gross = sum(bids[i] * 375 for i in T6) if all(bids.get(i) for i in T6) else None
    add("laurels", "Heavy Crafting Bag", "Laurel Merchant · Lion’s Arch", 1, 0, gross,
        "1 Laurel. Assumes three random tier 6 materials with equal odds. Sell the contents.",
        "Heavy_Crafting_Bag")
    inputs = {"24294": 100, "24295": 2, "24277": 10}
    complete = all(bids.get("ask"+i) for i in inputs) and bids.get("24295")
    fee = sum(bids["ask"+i]*n for i,n in inputs.items()) if complete else 0
    add("shards", "Blood promotion", "Miyani · Mystic Forge, Lion’s Arch", 1, fee,
        10000 * bids["24295"] if complete else None,
        "1 shard buys 10 Philosopher’s Stones. Forge twice, each time using 5 stones, 50 Potent Blood, "
        "1 Powerful Blood and 5 Crystalline Dust. Low-yield scenario of 5 Powerful Blood per forge. "
        "Inputs priced at instant buy.", "Mystic_Forge/Material_Promotion")
    for key, title, vendor, price, fee, how in [
        ("contracts", "Cowrie League Trophy Crate", "Aksim · The Sinking Ruins, Crystal Oasis",
         50, 0, "50 contracts + 630 Karma. Complete the heart and sell the contents."),
        ("crests", "Bandit Skeleton Key", "Priory Historian · Camp Resolve, The Silverwastes",
         5, 0, "5 crests. Open a Lost Bandit Chest and sell tradable drops."),
        ("geodes", "Zephyrite Lockpick", "Zephyrite merchants · Dry Top",
         data["lockprice"], 104, f'{data["lockprice"]} geodes + 1s 04c. Open a Buried Locked Chest during the sandstorm.'),
    ]:
        add(key, title, vendor, price, fee, data[key+"loot"] * 1000 or None,
            how + " Uses your gross loot estimate.", title.replace(" ", "_"))
    for row in rows + locked:
        row["rate"] = (row["net"] * 1000 // row["spend"]
                       if row["net"] is not None and row["spend"] else None)
    rows.sort(key=lambda r: (r["net"] is not None, r["net"] or 0), reverse=True)
    picks, left = allocate(rows, data, gold)
    return dict(base, picks=picks, total=sum(p["net"] for p in picks), cost=gold-left, left=left)
