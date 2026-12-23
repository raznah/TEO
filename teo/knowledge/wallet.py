"""One-request wallet access. Only public prices are cached."""
import json
from datetime import datetime, timezone
from http.client import HTTPException
from threading import Lock
from time import monotonic
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen

from teo.knowledge.loader import load_json

FIELDS = {1: "coin", 2: "karma", 45: "volatile", 32: "unbound",
          3: "laurels", 23: "shards", 34: "contracts", 25: "geodes", 27: "crests"}
CURRENCIES = {"karma":"Karma", "volatile":"Volatile Magic", "unbound":"Unbound Magic",
              "laurels":"Laurels", "shards":"Spirit Shards", "contracts":"Trade Contracts",
              "geodes":"Geodes", "crests":"Bandit Crests"}
YIELDS = load_json("wallet_yields.json")
ITEMS = sorted({"77604"} | set(YIELDS["shipments"]["items"]) | set(YIELDS["bundles"]["items"]))
BASE = "https://api.guildwars2.com/v2/"
_lock = Lock()
_until = 0
_snapshot = ({}, None)


class WalletError(Exception):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def read_wallet(key, *, catalogue=False):
    if not isinstance(key, str) or not 10 <= len(key) <= 1024 or not key.isascii() or not all(
            c.isalnum() or c in '-._' for c in key):
        raise WalletError("Check the API key format.")
    try:
        req = Request(BASE + "account/wallet", headers={"Authorization": "Bearer " + key})
        with build_opener(NoRedirect()).open(req, timeout=9) as response:
            rows = json.loads(response.read(256000))
        if not isinstance(rows, list) or not rows:
            raise ValueError()
        result = dict.fromkeys(FIELDS.values(), 0)
        amounts = {}
        seen = False
        for row in rows:
            if catalogue:
                number, amount = row["id"], row["value"]
                if (type(number) is not int or number <= 0 or number in amounts
                        or type(amount) is not int or not 0 <= amount < 2**53):
                    raise ValueError()
                amounts[number] = amount
            if row["id"] in FIELDS:
                value = row["value"]
                if type(value) is not int or value < 0:
                    raise ValueError()
                result[FIELDS[row["id"]]] = value
                seen = True
        if not seen:
            raise ValueError()
        if catalogue:
            result["amounts"] = amounts
        return result
    except HTTPError as exc:
        if exc.code in (400, 401, 403):
            raise WalletError("Check that the key is valid and Wallet access is enabled.") from None
        raise WalletError("GW2 wallet unavailable. Retry later or enter balances manually.") from None
    except (OSError, HTTPException, ValueError, TypeError, KeyError):
        raise WalletError("Could not read the wallet. Retry or use manual entry.") from None


def prices():
    global _until, _snapshot
    with _lock:
        if monotonic() < _until:
            return _snapshot
        try:
            with urlopen(BASE + "commerce/prices?ids=" + ",".join(ITEMS), timeout=8) as response:
                rows = json.loads(response.read(256000))
            bids = {str(r["id"]): r["buys"]["unit_price"] for r in rows
                    if r["buys"]["quantity"] > 0 and type(r["buys"]["unit_price"]) is int
                    and r["buys"]["unit_price"] > 0}
            bids.update({"ask"+str(r["id"]): r["sells"]["unit_price"] for r in rows
                         if r.get("sells", {}).get("quantity", 0) > 0
                         and type(r["sells"].get("unit_price")) is int and r["sells"]["unit_price"] > 0})
        except (OSError, HTTPException, ValueError, TypeError, KeyError):
            bids = {}
        _snapshot = bids, datetime.now(timezone.utc).strftime("%H:%M UTC") if bids else None
        _until = monotonic() + (300 if bids else 30)
        return _snapshot


EXPANSIONS = {
    "HeartOfThorns": "Heart of Thorns", "PathOfFire": "Path of Fire",
    "EndOfDragons": "End of Dragons", "SecretsOfTheObscure": "Secrets of the Obscure",
    "JanthirWilds": "Janthir Wilds", "VisionsOfEternity": "Visions of Eternity",
}

SEASONS = {
    "S1": "Season 1", "S2": "Season 2", "S3": "Season 3",
    "S4": "Season 4", "S5": "The Icebrood Saga (Season 5)",
}
