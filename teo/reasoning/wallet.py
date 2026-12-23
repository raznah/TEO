"""Compare independent choices against the same wallet, without reinvestment."""
from teo.knowledge.wallet import EXPANSIONS, YIELDS

MAPS = {
    "istan": ("PathOfFire", "S4", "Season 4 · Daybreak"),
    "ember": ("HeartOfThorns", "S3", "Season 3 · Rising Flames"),
    "fen": ("HeartOfThorns", "S3", "Season 3 · Out of the Shadows"),
}


def money(copper):
    if copper is None:
        return "Unpriced"
    n = abs(copper)
    return ("−" if copper < 0 else "") + f"{n // 10000:,}g {n // 100 % 100:02d}s {n % 100:02d}c"


def plan(wallet, bids, wintersday=False, gifts_used=0, agents_used=0, reserve=0, focus="all"):
    options = []
    spendable = max(0, wallet["coin"] - reserve)

    def option(currency, title, vendor, qty, spend, fee, weights, link, how, zone=None):
        gross = sum(bids.get(i, 0) * weight for i, weight in weights.items())
        known = all(bids.get(i, 0) > 0 for i in weights)
        # Expected item counts per 1,000 boxes. Round down only after aggregation.
        gain = gross * 85 - fee * 100000 if known else None
        net = qty * gain // 100000 if known else None
        status = ("Insufficient funds or limit reached" if not qty else
                  "Missing bids" if not known else "Hold" if net <= 0 else "Profitable estimate")
        options.append(dict(zone=zone, currency=currency, title=title, vendor=vendor, qty=qty,
                            spend=spend, cost=qty * fee, net=net, link=link, how=how,
                            status=status, unit=gain // 100000 if known else None))

    for zone, currency, label, title, place, price, fee, kind in [
        ("istan", "volatile", "Volatile Magic", "Trophy Shipment", "Alaleh · Chalon Docks, Domain of Istan",
         250, 10000, "shipments"),
        ("ember", "unbound", "Unbound Magic", "Magic-Warped Bundle", "Scholar Surra · Infernal Cape, Ember Bay",
         1250, 4000, "bundles"),
        ("fen", "unbound", "Unbound Magic", "Magic-Warped Bundle", "Natto · Pride of the Pact, Bloodstone Fen",
         500, 10000, "bundles"),
    ]:
        qty = min(wallet[currency] // price, spendable // fee)
        option(label, title, place, qty, price * qty, fee, YIELDS[kind]["items"],
               YIELDS[kind]["source"], f"{price:,} magic + {money(fee)} each. Open and sell the materials.", zone)
        options[-1].update(magic_price=price, coin_price=fee)
    if wintersday:
        balance = wallet["karma"]
        qty = 0
        for index in range(gifts_used, 100):
            price = 700 + 350 * (index // 10)
            if balance < price:
                break
            balance -= price
            qty += 1
        option("Karma", "Wintersday Gift", "Charity Corps Seraph · Crown Pavilion, Divinity’s Reach",
               qty, wallet["karma"] - balance, 0, {"77604": 1000},
               "https://wiki.guildwars2.com/wiki/Wintersday_Gift",
               "Sell unopened. Counts only the first 100 daily karma-only gifts. Each ten cost more.")
    if focus != "all":
        options = [row for row in options if row["currency"] == focus]
    options.sort(key=lambda row: row["net"] if row["net"] is not None else float("-inf"), reverse=True)
    restricted = []
    pact = focus in ("all", "Karma")
    if "access" in wallet:
        access = set(wallet["access"])
        eligible = []
        for row in options:
            zone = row["zone"]
            if zone:
                flag, season, episode = MAPS[zone]
                row["requires"] = EXPANSIONS[flag] + " · " + episode
                row["locked"] = flag not in access or season not in access
                if row["locked"]:
                    restricted.append(row)
                    continue
            eligible.append(row)
        options = eligible
        pact = pact and bool(access.intersection(EXPANSIONS))
    best = next((row for row in options if (row["net"] or 0) > 0), None)
    return dict(show_karma=pact, restricted=restricted, options=options, best=best, maps=min(6 - agents_used, wallet["karma"] // 5250),
                wintersday=wintersday, spendable=spendable)
