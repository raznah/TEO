"""Public GW2 Trading Post bids in copper. No API key needed."""
import json
from datetime import datetime, timezone
from http.client import HTTPException
from threading import Lock
from time import monotonic
from urllib.request import Request, urlopen

ITEMS = {96347: "ambergris", 95673: "fillet"}
URL = "https://api.guildwars2.com/v2/commerce/prices?ids=" + ",".join(map(str, ITEMS))
_lock = Lock()
_until = 0
_cached = {}


def fetch_bids():
    request = Request(URL, headers={"User-Agent": "TEO/0.4 GW2 companion"})
    with urlopen(request, timeout=5) as response:
        rows = json.loads(response.read(65536))
    prices = {}
    if isinstance(rows, list):
        for row in rows:
            if not isinstance(row, dict) or type(row.get("id")) is not int:
                continue
            key = ITEMS.get(row["id"])
            bid = row.get("buys")
            if key and isinstance(bid, dict) and type(bid.get("unit_price")) is int:
                if bid["unit_price"] > 0 and bid.get("quantity", 0) > 0:
                    prices[key] = bid["unit_price"]
    return prices


def market_snapshot():
    global _until, _cached
    with _lock:
        if monotonic() >= _until:
            try:
                bids = fetch_bids()
            except (OSError, ValueError, TypeError, HTTPException):
                bids = {}
            _cached = {"bids": bids, "checked": datetime.now(timezone.utc).strftime("%H:%M UTC")}
            _until = monotonic() + (300 if bids else 60)
        return _cached
