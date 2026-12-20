"""Read the current UTC row under each vendor heading, never the archive."""
import os
import sys
import json
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from http.client import HTTPException
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock
from urllib.request import Request, urlopen

URL = "https://wiki.guildwars2.com/wiki/Daily_Catch"
CACHE = Path.home() / ".teo" / "daily-catch-v1.json"
if getattr(sys, "frozen", False) and "LOCALAPPDATA" in os.environ:
    CACHE = Path(os.environ["LOCALAPPDATA"]) / "TEO" / "daily-catch-v1.json"
LOCK = Lock()
VENDORS = ("arborstone", "lowland_shore", "janthir_syntri", "mistburned_barrens")
MONTHS = "January February March April May June July August September October November December".split()


def clean(text):
    return " ".join(text.replace("\u200b", "").split())


class CatchParser(HTMLParser):
    def __init__(self, day):
        super().__init__()
        self.day = day
        self.vendor = None
        self.heading = self.cell = None
        self.row = []
        self.reports = {}
        self.dated = False

    def handle_starttag(self, tag, attrs):
        if tag in ("h2", "h3", "h4", "h5", "h6"):
            self.heading = []
            self.vendor = None
        elif tag == "tr":
            self.row = []
        elif tag in ("td", "th"):
            self.cell = []
        elif tag == "br":
            self.handle_data(" ")

    def handle_data(self, data):
        if self.heading is not None:
            self.heading.append(data)
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if self.heading is not None and tag in ("h2", "h3", "h4", "h5", "h6"):
            name = clean("".join(self.heading)).lower()
            self.heading = None
            self.vendor = next((v for v in VENDORS if v.replace("_", " ") in name
                                and "fishmonger" in name), None)
        elif tag in ("td", "th") and self.cell is not None:
            self.row.append(clean("".join(self.cell)))
            self.cell = None
        elif tag == "tr" and self.vendor and self.row:
            self.read_row()

    def read_row(self):
        if "previous daily catches" in self.row[0].lower():
            self.vendor = None
            return
        match = re.fullmatch(r"([A-Za-z]+) (\d{1,2}), (\d{4})", self.row[0])
        if not match:
            return
        vendor, self.vendor = self.vendor, None
        month, day, year = match.groups()
        self.dated = True
        if (month != MONTHS[self.day.month - 1] or int(day) != self.day.day
                or int(year) != self.day.year or len(self.row) < 7):
            return
        _, fish, rarity, region, hole, bait, time = self.row[:7]
        grade = re.search(r"^(?:[DEF]\s*)?(Masterwork|Rare|Exotic)$", rarity)
        if not grade or not fish or len(fish) > 95:
            return
        if vendor == "arborstone" and grade[1] != "Rare":
            return
        self.reports[vendor] = {
            "name": re.sub(r"\s*\(after update\)$", "", fish, flags=re.I),
            "rarity": grade[1], "region": region[:200],
            "hole": hole.removeprefix("Fishing Hole:").strip()[:150],
            "bait": bait.removeprefix("Favored Bait:").strip()[:100],
            "time": time.removeprefix("Time of Day:").strip()[:120],
        }


def download():
    request = Request(URL, headers={"User-Agent": "TEO/0.3 (GW2 companion; github.com/raznah/TEO)"})
    with urlopen(request, timeout=5) as response:
        body = response.read(4_000_001)
    if len(body) > 4_000_000:
        raise ValueError("Oversized Wiki response")
    return body.decode("utf-8")


def read_cache(now):
    try:
        data = json.loads(CACHE.read_text(encoding="utf-8"))
        stamp = datetime.fromisoformat(data["checked"])
        ttl = 180 if data["state"] != "current" else 900
        if (stamp.date() == now.date() and 0 <= (now - stamp).total_seconds() < ttl
                and isinstance(data["reports"], dict)
                and all(isinstance(row, dict) and all(isinstance(row.get(k), str)
                        for k in ("name", "rarity", "region", "hole", "bait", "time"))
                        for row in data["reports"].values())):
            return data
    except (OSError, ValueError, TypeError, KeyError):
        pass
    return None


def get_reports():
    with LOCK:
        now = datetime.now(timezone.utc)
        cached = read_cache(now)
        if cached is not None:
            return cached
        result = {"checked": now.isoformat(), "state": "offline", "reports": {}}
        try:
            parser = CatchParser(now.date())
            parser.feed(download())
            parser.close()
            if parser.dated:
                result.update(state="current" if parser.reports else "waiting", reports=parser.reports)
            else:
                result["state"] = "unrecognized"
        except (OSError, HTTPException, ValueError):
            pass
        if datetime.now(timezone.utc).date() != now.date():
            return {"checked": now.isoformat(), "state": "waiting", "reports": {}}
        try:
            CACHE.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile("w", dir=CACHE.parent, delete=False, encoding="utf-8") as tmp:
                json.dump(result, tmp)
            Path(tmp.name).replace(CACHE)
        except OSError:
            pass  # A read-only profile can still display this response.
        return result
