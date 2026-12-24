"""Read selected GW2 stores. Only item protection choices are saved."""
import json
from time import time
import os
from collections import Counter
from queue import SimpleQueue
from concurrent.futures import CancelledError, ThreadPoolExecutor
from http.client import HTTPException
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Event, Lock
from urllib.parse import quote
from urllib.error import HTTPError
from urllib.request import Request, build_opener

from .wallet import BASE, NoRedirect, WalletError

SOURCES = {"bank": "Bank", "materials": "Material Storage"}
RULES = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".teo") / "TEO" / "inventory-rules.json"
_lock = Lock()
_pool = ThreadPoolExecutor(max_workers=4)


_stopping = Event()
_submit_lock = Lock()


def stop_scans():
    """Called only at process exit, never when closing an inventory tab."""
    with _submit_lock:
        _stopping.set()
        _pool.shutdown(wait=False, cancel_futures=True)


def check_running():
    if _stopping.is_set():
        raise WalletError("TEO is closing. Scan again after restarting.")


def get(path, key=None):
    check_running()
    if key is not None:
        if not isinstance(key, str) or not 10 <= len(key) <= 1024 or not key.isascii() or not all(
                c.isalnum() or c in '-._' for c in key):
            raise WalletError("Check your API key format.")
        headers = {"Authorization": "Bearer " + key}
    else:
        headers = {}
    try:
        req = Request(BASE + path, headers=headers)
        with build_opener(NoRedirect()).open(req, timeout=9) as response:
            return json.loads(response.read(8000000))
    except HTTPError as exc:
        if key and exc.code in (400, 401, 403):
            raise WalletError("Check the API key and Inventories permission.") from None
        if not key and exc.code == 404:
            return []
    except (OSError, HTTPException, ValueError):
        pass
    raise WalletError("GW2 data unavailable. Try again later.")


def verify_permissions(key):
    result = get("tokeninfo", key)
    permissions = result.get("permissions") if isinstance(result, dict) else None
    if not isinstance(permissions, list) or not all(
            name in permissions for name in ("account", "wallet", "inventories")):
        raise WalletError("Save requires Account, Wallet and Inventories. Your saved key is unchanged. "
                          "Use Import once for wallet-only access.")


def roster(key):
    try:
        names = get("characters", key)
    except WalletError:
        raise WalletError("Cannot load characters. Check Characters permission and try again.") from None
    if not isinstance(names, list) or not all(isinstance(n, str) and n for n in names):
        raise WalletError("Unexpected character list.")
    return sorted(names)


def bag_items(name, key):
    result = get("characters/" + quote(name, safe="") + "/inventory", key)
    bags = result.get("bags") if isinstance(result, dict) else None
    if not isinstance(bags, list):
        raise WalletError("Unexpected bag response.")
    rows = []
    for bag in bags:
        if bag is None:
            continue
        if not isinstance(bag, dict) or not isinstance(bag.get("inventory"), list):
            raise WalletError("Incomplete bag response.")
        rows.extend(bag["inventory"])
    return rows


def holdings(rows):
    if not isinstance(rows, list):
        raise WalletError("Unexpected inventory response.")
    owned, free = Counter(), Counter()
    for item in rows:
        if not isinstance(item, dict):
            continue
        i, n = item.get("id"), item.get("count")
        if type(i) is int and i > 0 and type(n) is int and n > 0:
            owned[i] += n
            if not item.get("binding") and not item.get("bound_to"):
                free[i] += n
    return owned, free


# Only cache public English names. A cached name never authorizes a sale.
_names = {}


def public_rows(path, ids):
    check_running()
    try:
        rows = get(path + "?ids=" + ",".join(map(str, ids)) +
                   ("&lang=en" if path == "items" else ""))
    except WalletError:
        return {}
    if not isinstance(rows, list):
        return {}
    return {r["id"]: r for r in rows if isinstance(r, dict)
            and type(r.get("id")) is int and r["id"] in ids}


def batch(ids, icons=None):
    # Resolve names independently of binding flags and market availability.
    items = public_rows("items", ids)
    missing = [i for i in ids if not items.get(i, {}).get("name")]
    if missing:
        # Retry incomplete responses in smaller groups, never one call per stack.
        for start in range(0, len(missing), 25):
            items.update(public_rows("items", missing[start:start + 25]))
    resolved, tradable = {}, {}
    for i, count in ids.items():
        item = items.get(i, {})
        icon = item.get("icon")
        if icons is not None and isinstance(icon, str) and icon.startswith("https://render.guildwars2.com/file/"):
            icons[i] = icon
        name = item.get("name")
        flags = item.get("flags")
        if not isinstance(name, str) or not name.strip():
            resolved[i] = (_names.get(i, f"Unknown item #{i}"), [], "Item data unavailable")
            continue
        name = name.strip()
        _names[i] = name
        if not isinstance(flags, list):
            resolved[i] = (name, [], "Trade status unavailable")
        elif "AccountBound" in flags or "SoulbindOnAcquire" in flags:
            resolved[i] = (name, [], "Bound item")
        else:
            if count:
                tradable[i] = count
            resolved[i] = (name, [], "Price unavailable")

    for start in range(0, len(tradable), 25):
        group = list(tradable)[start:start + 25]
        quotes = public_rows("commerce/listings", group)
        for i, quote in quotes.items():
            bids = quote.get("buys")
            if not isinstance(bids, list):
                continue
            remaining = tradable[i]
            levels = []
            for bid in bids:
                if not isinstance(bid, dict):
                    continue
                price, count = bid.get("unit_price"), bid.get("quantity")
                if type(price) is int and type(count) is int and price > 0 and count > 0:
                    levels.append([price, min(count, remaining)])
                    remaining -= count
                    if remaining <= 0:
                        break
            resolved[i] = (resolved[i][0], levels, "" if levels else "No buy orders")
    return resolved


def scan(sources, key, characters=(), *, progress=None):
    warnings, stacks, owned = [], {}, {}
    try:
        available = set(roster(key)) if characters else set()
    except WalletError:
        if progress is None:
            raise
        available = set()
    if progress is None and not set(characters).issubset(available):
        raise WalletError("Character list changed. Reload characters for this key.")
    def read_source(source):
        check_running()
        if source.startswith("char:") and source[5:] not in available:
            raise WalletError("Character unavailable. Check roster and permissions.")
        rows = (get("account/" + source, key) if source in SOURCES
                else bag_items(source[5:], key))
        return holdings(rows)

    order = [*sources, *("char:" + name for name in characters)]
    completed = SimpleQueue()
    with _submit_lock:
        check_running()
        jobs = {_pool.submit(read_source, name): name for name in order}
    # Callbacks also run for queued work cancelled during shutdown.
    for future in jobs:
        future.add_done_callback(completed.put)
    for _ in jobs:
        future = completed.get()
        source = jobs[future]
        try:
            owned[source], stacks[source] = future.result()
        except CancelledError:
            raise WalletError("Inventory scan cancelled during shutdown.") from None
        except WalletError as exc:
            warnings.append(SOURCES.get(source, source[5:]) + " · " + str(exc))
        if progress is not None:
            progress.append(dict(name=SOURCES.get(source, source[5:]), ok=source in stacks,
                                 checked=int(time()*1000)))
    owned = {name: owned[name] for name in order if name in owned}
    stacks = {name: stacks[name] for name in order if name in stacks}
    if not stacks:
        raise WalletError(" ".join(warnings))
    partial = bool(warnings)
    totals = sum(stacks.values(), Counter())
    ids = sorted(set().union(*owned.values()))
    chunks = [{i: totals[i] for i in ids[j:j+100]} for j in range(0, len(ids), 100)]
    icons = {}
    info = {}
    with _submit_lock:
        check_running()
        pending = [_pool.submit(batch, chunk, icons) for chunk in chunks]
    try:
        for future in pending:
            info.update(future.result())
    except CancelledError:
        raise WalletError("Inventory scan cancelled during shutdown.") from None
    check_running()
    missing = sum(reason == "Item data unavailable" for _, _, reason in info.values())
    if missing:
        warnings.append(f"Item details unavailable for {missing} item types. Retry the scan later.")
    if any(reason == "Price unavailable" for _, _, reason in info.values()):
        warnings.append("Some prices are unavailable. Unpriced items are excluded.")
    def positions(groups, i):
        return {k: counts[i] for k, counts in groups.items() if counts[i]}

    finder, sales = [], []
    for i in ids:
        name, bids, reason = info[i]
        counts = positions(owned, i)
        bound = sum(counts.values()) - totals[i] if reason != "Bound item" else sum(counts.values())
        finder.append(dict(id=i, name=name, icon=icons.get(i), locations=counts, bound=bound))
        if totals[i] and reason != "Bound item":
            sales.append(dict(id=i, name=name, bids=bids, reason=reason,
                              bank=stacks.get("bank", {}).get(i, 0),
                              materials=stacks.get("materials", {}).get(i, 0),
                              locations=positions(stacks, i)))
    return dict(partial=partial, warnings=warnings, rows=sales, finder=finder, characters=list(characters))


def valid_rule(value):
    return value == "all" or type(value) is int and 0 <= value <= 10**9


def rules(change=None):
    with _lock:
        try:
            try:
                current = json.loads(RULES.read_text(encoding="utf-8"))
            except FileNotFoundError:
                current = {}
            if not isinstance(current, dict) or not all(
                    k.isdecimal() and valid_rule(v) for k, v in current.items()):
                raise ValueError()
            if change:
                i, value = change
                if value == 0:
                    current.pop(str(i), None)
                else:
                    current[str(i)] = value
                RULES.parent.mkdir(parents=True, exist_ok=True)
                with NamedTemporaryFile("w", dir=RULES.parent, delete=False) as tmp:
                    json.dump(current, tmp)
                os.replace(tmp.name, RULES)
            return current
        except (ValueError, OSError):
            raise WalletError("Cannot load or save protection rules. Sales review paused.") from None
