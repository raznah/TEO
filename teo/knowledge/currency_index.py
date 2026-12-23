"""Public GW2 metadata only. Never cache account balances here."""
import json
import re
from http.client import HTTPException
from threading import Lock
from time import monotonic
from urllib.request import urlopen

from teo.knowledge.loader import load_json
from teo.knowledge.wallet import BASE

INDEX = load_json("currency_index.json")
ITEM_IDS = [r["id"] for r in INDEX["items"]]
_lock = Lock()
_until = 0
_live = None


def normalize(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError()
    result = {}
    for row in rows:
        number = row["id"]
        if type(number) is not int or number <= 0 or number in result:
            raise ValueError()
        icon = row.get("icon") or ""
        result[number] = dict(
            id=number, name=str(row.get("name") or "").strip(),
            description=re.sub(r"<[^>]*>", "", str(row.get("description") or "")),
            icon=icon if re.fullmatch(r"https://render\.guildwars2\.com/file/[\da-fA-F]+/\d+\.png", icon) else "",
            order=int(row.get("order", 9999)))
    return list(result.values())


def catalogue():
    global _until, _live
    with _lock:
        if monotonic() >= _until:
            try:
                with urlopen(BASE + "currencies?ids=all", timeout=5) as response:
                    rows = normalize(json.loads(response.read(512000)))
                if not {1, 2, 45}.issubset({r["id"] for r in rows}):
                    raise ValueError()
                _live = rows
                _until = monotonic() + 21600
            except (OSError, HTTPException, ValueError, TypeError, KeyError, OverflowError):
                _live = None
                _until = monotonic() + 60
        return _live
