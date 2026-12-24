"""Loopback-only wallet view using per-user Windows credentials."""
from flask import Blueprint, abort, jsonify, render_template, request
from teo.knowledge.festivals import get_current_festival
from teo.knowledge import wallet, wallet_key, inventory, currency_index
from teo.knowledge import account_sources
from hashlib import sha256
from threading import Lock, Thread
from secrets import token_urlsafe
from time import time

_key_lock = Lock()
# Guarded by _key_lock. Keep only scan output, never keys or protection rules.
_refreshes = {}
_reviews = {}
_recent_wallet = {}
_account_generation = 0


def _invalidate_reviews():
    global _account_generation
    _account_generation += 1
    _refreshes.clear()
    _reviews.clear()
    _recent_wallet.clear()


from teo.reasoning.wallet import money, plan

bp = Blueprint("wallet", __name__, url_prefix="/wallet")


from teo.reasoning.exchange import exchange, STARTS

exchange_bp = Blueprint("exchange", __name__)


@exchange_bp.get("/exchange")
def exchange_page():
    return render_template("wallet.html", trading=True, currencies=wallet.CURRENCIES,
                           wintersday=seasonal(), expansions=wallet.EXPANSIONS, seasons=wallet.SEASONS)


@exchange_bp.before_request
@bp.before_request
def local_only():
    if request.remote_addr not in ("127.0.0.1", "::1") or request.host.split(":")[0] not in ("127.0.0.1", "localhost"):
        abort(403)
    if request.method == "POST":
        request.max_content_length = 32768 if request.path in ("/wallet/inventory", "/wallet/background") else 4096
        if (request.headers.get("Origin") != request.host_url.rstrip("/")
                or not request.is_json or request.headers.get("X-TEO") != "wallet"):
            abort(403)


@exchange_bp.after_request
@bp.after_request
def private(response):
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; script-src 'self'; style-src 'self'; "
        "img-src 'self' https://render.guildwars2.com; connect-src 'self'; "
        "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
    return response


def seasonal():
    return (get_current_festival() or {}).get("id") == "wintersday"


@bp.get("/currencies")
def currency_metadata():
    return jsonify(rows=currency_index.catalogue())


def _read_balances(key, data):
    if isinstance(data, dict) and data.get("catalogue") is True:
        return wallet.read_wallet(key, catalogue=True)
    return wallet.read_wallet(key)


@bp.get("")
def index():
    return render_template("wallet.html", catalogue=currency_index.INDEX, currencies=wallet.CURRENCIES, wintersday=seasonal(), expansions=wallet.EXPANSIONS, seasons=wallet.SEASONS)


@bp.post("/import")
def balances():
    data = request.get_json()
    try:
        key = data.get("key") if isinstance(data, dict) else None
        values = _read_balances(key, data)
        with _key_lock:
            _invalidate_reviews()
        return jsonify(values)
    except wallet.WalletError as exc:
        return jsonify(error=str(exc)), 400


@bp.post("/connect")
@bp.post("/refresh")
@bp.post("/forget")
def saved_wallet():
    data = request.get_json()
    if not isinstance(data, dict):
        return jsonify(error="Invalid request."), 400
    with _key_lock:
        try:
            if request.path.endswith("/forget"):
                account_sources.forget()
                wallet_key.forget()
                _invalidate_reviews()
                return jsonify(saved=False)
            connecting = request.path.endswith("/connect")
            key = data.get("key") if connecting else wallet_key.read()
            if key is None and not connecting:
                return jsonify(saved=False)
            if not connecting and data.get("session") is True:
                owner = sha256(key.encode()).digest()
                if (owner == _recent_wallet.get("owner") and data.get("reuse") and data["reuse"] == _recent_wallet["data"].get("ticket")
                        and 0 <= time()*1000 - _recent_wallet["data"]["checked"] < 300000):
                    return jsonify(saved=True, reused=True, **_recent_wallet["data"])
                balances = wallet.read_wallet(key, catalogue=True)
                snapshot = dict(ticket=token_urlsafe(24), balances=balances, checked=int(time()*1000))
                _recent_wallet.update(owner=owner, data=snapshot)
                return jsonify(saved=True, **snapshot)
            balances = _read_balances(key, data)
            if connecting:
                inventory.verify_permissions(key)
                account_sources.forget()
                wallet_key.save(key)
                _invalidate_reviews()
            return jsonify(saved=True, balances=balances)
        except wallet.WalletError as exc:
            return jsonify(error=str(exc)), 400
        except (OSError, UnicodeError):
            return jsonify(error="Windows Credential Manager unavailable. Use manual balances or Import once."), 503


@bp.post("/plan")
def estimate():
    data = request.get_json()
    limits = {**dict.fromkeys(wallet.FIELDS.values(), 10**12), "reserve": 10**12, "gifts": 100, "agents": 6}
    if isinstance(data, dict):
        for key in ("laurels", "shards", "contracts", "geodes", "crests"):
            data.setdefault(key, 0)
    trading = isinstance(data, dict) and data.get("exchange") is True
    if trading:
        limits.update(contractsloot=10**8, geodesloot=10**8, crestsloot=10**8)
        if type(data.get("lockprice")) is not int or data["lockprice"] not in (26,23,20,17,13):
            return "Invalid lockpick price", 400
    if not isinstance(data, dict) or any(type(data.get(k)) is not int or not 0 <= data[k] <= n
                                         for k, n in limits.items()):
        return "Invalid balances", 400
    focus = data.get("focus", "all")
    if focus not in ("all", *wallet.CURRENCIES.values()):
        return "Invalid currency", 400
    access = data.setdefault("access", [])
    if not isinstance(access, list) or not all(isinstance(x, str) and
            (x in wallet.EXPANSIONS or x in wallet.SEASONS) for x in access):
        return "Invalid content selection", 400
    bids, checked = wallet.prices()
    if trading:
        return render_template("_wallet_plan.html", **exchange(data, bids, seasonal()),
                               trading=True, money=money, checked=checked)
    summary = plan(data, bids, seasonal(), data["gifts"], data["agents"], data["reserve"], focus)
    return render_template("_wallet_plan.html", **summary, starts=STARTS, checked=checked, money=money)


@bp.get("/inventory")
def review_inventory():
    return render_template("inventory.html", item_currencies={row["id"]: row["season"] for row in currency_index.INDEX["items"]})


@bp.post("/sources")
def account_selection():
    data = request.get_json()
    if not isinstance(data, dict):
        return jsonify(error="Invalid selection."), 400
    try:
        with _key_lock:
            if data.get("action") == "forget":
                account_sources.forget()
                return jsonify(selection=None)
            key = wallet_key.read()
            if data.get("action") == "save":
                token = data.get("review")
                record = _reviews.get(token) if isinstance(token, str) else None
                if not key or not record or record[1]["oneTime"]:
                    return jsonify(error="Scan with your saved key before remembering sources."), 409
                account_sources.save(key, record[0], record[1]["characters"])
            return jsonify(selection=account_sources.read(key))
    except (OSError, UnicodeError):
        return jsonify(error="Cannot access local source preferences."), 503


@bp.post("/inventory")
def inventory_action():
    data = request.get_json()
    if not isinstance(data, dict):
        return jsonify(error="Invalid request."), 400
    try:
        if data.get("action") == "rules":
            return jsonify(rules=inventory.rules())
        if data.get("action") == "protect":
            i, value = data.get("id"), data.get("value")
            if type(i) is not int or not 0 < i <= 10**9 or not inventory.valid_rule(value):
                return jsonify(error="Invalid item or reserve."), 400
            return jsonify(rules=inventory.rules((i, value)))
        sources = data.get("sources", [])
        names = data.get("characters", [])
        unified = data.get("action") == "account"
        progress = [] if unified else None
        if unified:
            if "key" in data:
                return jsonify(error="Use the saved account."), 400
            with _key_lock:
                expected = _account_generation
                profile = account_sources.read(wallet_key.read())
            if profile != data.get("selection"):
                return jsonify(error="Sources changed. Reload Wallet."), 409
            if profile:
                sources, names = profile["sources"], profile["characters"]
                data["action"] = "scan"
            elif data.get("review"):
                data["action"] = "refreshMap"
            else:
                data["action"] = "scan"
        repeat = data.get("action") == "refreshMap"
        previous = None
        if repeat:
            if "key" in data or names or not isinstance(data.get("review"), str):
                return jsonify(error="Choose inventory sources again."), 400
            with _key_lock:
                previous = _reviews.get(data["review"])
                if (not previous or previous[0] != sources or previous[1]["oneTime"]):
                    return jsonify(error="Refresh these sources in Inventory first."), 409
                names = previous[1]["characters"]
                data["action"] = "scan"
        if data.get("action") != "roster" and (
                data.get("action") != "scan" or not isinstance(sources, list)
                or not isinstance(names, list) or not (sources or names) or len(names) > 128
                or not all(isinstance(n, str) and 1 <= len(n) <= 64 for n in names)
                or len(set(names)) != len(names)
                or not all(isinstance(s, str) and s in inventory.SOURCES for s in sources)
                or len(set(sources)) != len(sources)):
            return jsonify(error="Select storage or characters to scan."), 400
        with _key_lock:
            if repeat and _reviews.get(data["review"]) is not previous:
                return jsonify(error="Review changed. Open Inventory again."), 409
            if unified and expected != _account_generation:
                return jsonify(error="Account changed. Reload Wallet."), 409
            generation = _account_generation
            key = data["key"] if "key" in data else wallet_key.read()
        if not isinstance(key, str) or not key:
            return jsonify(error="Save a key in Advanced Settings or enter a one-time inventory key."), 400
        if data["action"] == "roster":
            return jsonify(characters=inventory.roster(key))
        if unified:
            try:
                result = inventory.scan(sources, key, names, progress=progress)
            except wallet.WalletError as exc:
                return jsonify(error=str(exc), progress=progress), 400
        else:
            result = inventory.scan(sources, key, names) if names else inventory.scan(sources, key)
        rules = inventory.rules()
        with _key_lock:
            if generation != _account_generation:
                return jsonify(error="Account changed. Scan again."), 409
            if repeat:
                if _reviews.get(data["review"]) is not previous:
                    return jsonify(error="Review changed. Open Inventory again."), 409
                _reviews.pop(data["review"])
            token = token_urlsafe(24)
            result.update(checked=int(time()*1000), oneTime="key" in data)
            # Bound memory when tabs are closed without an explicit clear.
            if len(_reviews) >= 8:
                _reviews.pop(next(iter(_reviews)))
            _reviews[token] = (sources, result)
        if unified:
            return jsonify(review=token, sources=sources, progress=progress)
        if repeat:
            return jsonify(review=token)
        return jsonify(**result, review=token, rules=rules)
    except wallet.WalletError as exc:
        return jsonify(error=str(exc)), 400
    except (OSError, UnicodeError):
        return jsonify(error="Saved key unavailable. Try a one-time inventory key."), 503


@bp.post("/inventory/review")
def cached_review():
    data = request.get_json()
    token = data.get("review") if isinstance(data, dict) else None
    if not isinstance(token, str):
        return jsonify(error="Invalid review."), 400
    with _key_lock:
        if data.get("discard") is True:
            _reviews.pop(token, None)
            return jsonify(cleared=True)
        record = _reviews.get(token)
        if not record or record[0] != data.get("sources"):
            return jsonify(error="Review expired. Scan selected sources again."), 410
        if data.get("mapOnly") is True:
            scan = record[1]
            counts = {row["id"]: sum(row["locations"].values()) for row in scan["finder"]
                      if row["id"] in currency_index.ITEM_IDS}
            return jsonify(counts=counts, partial=scan.get("partial", False),
                           checked=scan["checked"], oneTime=scan["oneTime"], characterCount=len(scan.get("characters", [])))
        try:
            return jsonify(**record[1], rules=inventory.rules())
        except (wallet.WalletError, OSError):
            return jsonify(error="Check protection rules before restoring this review."), 503


@exchange_bp.get('/settings')
@bp.get('/capabilities')
def capabilities_page():
    from .knowledge import farm_routes
    from .knowledge.session_inputs import CONFIRM
    from .knowledge import activity_catalogue
    try:
        prefs = activity_catalogue.read()
    except (OSError, ValueError):
        prefs = None
    labels = CONFIRM | farm_routes.REQUIRE
    return render_template('account_capabilities.html', saved=farm_routes.remembered(),
                           prefs=prefs, groups=activity_catalogue.GROUPS,
                           expansions=wallet.EXPANSIONS, seasons=wallet.SEASONS,
                           equipment=sorted((key, labels[key]) for key in farm_routes.REMEMBER))


@bp.post('/capabilities')
def read_capabilities():
    from .knowledge import account_capabilities as account
    from .reasoning.account_capabilities import fishing_summary
    data = request.get_json()
    requested = data.get('sections') if isinstance(data, dict) else None
    if (not isinstance(requested, list) or not requested or
            not all(isinstance(s, str) and s in account.SCOPES for s in requested)):
        return jsonify(error='Choose one or more sections.'), 400
    try:
        if 'key' in data:
            key = data['key']
        else:
            with _key_lock:
                key = wallet_key.read()
        if not isinstance(key, str) or not key:
            return jsonify(error='Save a key in Advanced Settings or enter a one-time key.'), 400
        sections = account.scan(key, requested)
        return jsonify(sections=sections, fishing=fishing_summary(sections))
    except (wallet.WalletError, ValueError):
        return jsonify(error='Could not verify the key. Check it or try again later.'), 400
    except OSError:
        return jsonify(error='Saved key unavailable. Try a one-time key.'), 503


class _RefreshProgress:
    def __init__(self, token, job):
        self.token = token
        self.job = job

    def append(self, row):
        with _key_lock:
            if _refreshes.get(self.token) is not self.job:
                raise wallet.WalletError("Refresh invalidated.")
            self.job["progress"].append(row)


def _refresh_worker(token, job, key, sources, names):
    progress = _RefreshProgress(token, job)
    balances = result = None
    error = None
    try:
        try:
            balances = wallet.read_wallet(key, catalogue=True)
        except wallet.WalletError:
            pass
        checked = int(time()*1000)
        progress.append(dict(name="Wallet", ok=balances is not None, checked=checked))
        if sources or names:
            result = inventory.scan(sources, key, names, progress=progress)
            inventory.rules()
    except Exception:
        # Never publish exception text from authenticated requests.
        result = None
        error = "Inventory could not be updated. Check access and retry."
    with _key_lock:
        if _refreshes.get(token) is not job:
            return
        if balances is not None:
            snapshot = dict(ticket=token_urlsafe(24), balances=balances, checked=checked)
            _recent_wallet.update(owner=sha256(key.encode()).digest(), data=snapshot)
            job["ticket"] = snapshot["ticket"]
        if result is not None:
            ref = token_urlsafe(24)
            result.update(checked=int(time()*1000), oneTime=False)
            if len(_reviews) >= 8:
                _reviews.pop(next(iter(_reviews)))
            _reviews[ref] = (sources, result)
            job.update(review=ref, sources=sources)
        job.update(done=True, error=error, finished=time())


@bp.post("/background")
def background():
    data = request.get_json()
    token = data.get("token") if isinstance(data, dict) else None
    if not isinstance(token, str) or len(token) != 32 or not all(c in '0123456789abcdef' for c in token):
        return jsonify(error="Invalid refresh reference."), 400
    with _key_lock:
        for ref, old in list(_refreshes.items()):
            if old["done"] and time() - old["finished"] > 900:
                del _refreshes[ref]
        if token in _refreshes:
            return jsonify(_refreshes[token])
        if data.get("start") is not True:
            return jsonify(error="Refresh expired. Start a new refresh."), 410
        if any(not entry["done"] for entry in _refreshes.values()):
            return jsonify(error="An account refresh is already running."), 409
        try:
            key = wallet_key.read()
            selected = account_sources.read(key)
        except (OSError, UnicodeError):
            return jsonify(error="Saved account unavailable."), 503
        if not key or "key" in data or selected != data.get("selection"):
            return jsonify(error="Check the saved account and reload Wallet."), 409
        if selected:
            sources, names = selected["sources"], selected["characters"]
        else:
            sources, names = data.get("sources", []), []
            if data.get("review"):
                ref = data["review"]
                record = _reviews.get(ref) if isinstance(ref, str) else None
                if not record or record[0] != sources or record[1]["oneTime"]:
                    return jsonify(error="Review changed. Check sources in Inventory."), 409
                names = record[1]["characters"]
        if (not isinstance(sources, list) or not isinstance(names, list) or len(names) > 128
                or not all(isinstance(s, str) and s in inventory.SOURCES for s in sources)
                or not all(isinstance(n, str) and 1 <= len(n) <= 64 for n in names)
                or len(set(names)) != len(names) or len(set(sources)) != len(sources)):
            return jsonify(error="Invalid source selection."), 400
        if len(_refreshes) >= 8:
            del _refreshes[next(iter(_refreshes))]
        job = dict(done=False, progress=[], total=1+len(sources)+len(names))
        _refreshes[token] = job
        Thread(target=_refresh_worker, args=(token, job, key, sources, names),
               name="TEO account refresh", daemon=True).start()
        return jsonify(job)
