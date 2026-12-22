"""Loopback-only wallet view using per-user Windows credentials."""
from flask import Blueprint, abort, jsonify, render_template, request
from teo.knowledge.festivals import get_current_festival
from teo.knowledge import wallet, wallet_key, inventory
from threading import Lock

_key_lock = Lock()
from teo.reasoning.wallet import money, plan

bp = Blueprint("wallet", __name__, url_prefix="/wallet")


from teo.reasoning.exchange import exchange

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
        request.max_content_length = 4096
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


@bp.get("")
def index():
    return render_template("wallet.html", currencies=wallet.CURRENCIES, wintersday=seasonal(), expansions=wallet.EXPANSIONS, seasons=wallet.SEASONS)


@bp.post("/import")
def balances():
    data = request.get_json()
    try:
        key = data.get("key") if isinstance(data, dict) else None
        values = wallet.read_wallet(key)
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
                wallet_key.forget()
                return jsonify(saved=False)
            connecting = request.path.endswith("/connect")
            key = data.get("key") if connecting else wallet_key.read()
            if key is None and not connecting:
                return jsonify(saved=False)
            balances = wallet.read_wallet(key)
            if connecting:
                inventory.verify_permissions(key)
                wallet_key.save(key)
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
    return render_template("_wallet_plan.html", **summary, checked=checked, money=money)


@bp.get("/inventory")
def review_inventory():
    return render_template("inventory.html")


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
        sources = data.get("sources")
        if (data.get("action") != "scan" or not isinstance(sources, list) or not 1 <= len(sources) <= 2
                or not all(isinstance(s, str) and s in inventory.SOURCES for s in sources)
                or len(set(sources)) != len(sources)):
            return jsonify(error="Select Bank, Material Storage or both."), 400
        if "key" in data:
            key = data["key"]
        else:
            with _key_lock:
                key = wallet_key.read()
        if not isinstance(key, str) or not key:
            return jsonify(error="Save a key in Wallet or enter a one-time inventory key."), 400
        result = inventory.scan(sources, key)
        return jsonify(**result, rules=inventory.rules())
    except wallet.WalletError as exc:
        return jsonify(error=str(exc)), 400
    except (OSError, UnicodeError):
        return jsonify(error="Saved key unavailable. Try a one-time inventory key."), 503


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
            return jsonify(error='Save a key in Wallet or enter a one-time key.'), 400
        sections = account.scan(key, requested)
        return jsonify(sections=sections, fishing=fishing_summary(sections))
    except (wallet.WalletError, ValueError):
        return jsonify(error='Could not verify the key. Check it or try again later.'), 400
    except OSError:
        return jsonify(error='Saved key unavailable. Try a one-time key.'), 503
