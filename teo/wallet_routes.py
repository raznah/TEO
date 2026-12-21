"""Loopback-only wallet view using per-user Windows credentials."""
from flask import Blueprint, abort, jsonify, render_template, request
from teo.knowledge.festivals import get_current_festival
from teo.knowledge import wallet, wallet_key
from threading import Lock

_key_lock = Lock()
from teo.reasoning.wallet import money, plan

bp = Blueprint("wallet", __name__, url_prefix="/wallet")


@bp.before_request
def local_only():
    if request.remote_addr not in ("127.0.0.1", "::1") or request.host.split(":")[0] not in ("127.0.0.1", "localhost"):
        abort(403)
    if request.method == "POST":
        request.max_content_length = 4096
        if (request.headers.get("Origin") != request.host_url.rstrip("/")
                or not request.is_json or request.headers.get("X-TEO") != "wallet"):
            abort(403)


@bp.after_request
def private(response):
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
        "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
    return response


def seasonal():
    return (get_current_festival() or {}).get("id") == "wintersday"


@bp.get("")
def index():
    return render_template("wallet.html", wintersday=seasonal(), expansions=wallet.EXPANSIONS, seasons=wallet.SEASONS)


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
    if not isinstance(data, dict) or any(type(data.get(k)) is not int or not 0 <= data[k] <= n
                                         for k, n in limits.items()):
        return "Invalid balances", 400
    focus = data.get("focus", "all")
    if focus not in ("all", "Karma", "Volatile Magic", "Unbound Magic"):
        return "Invalid currency", 400
    access = data.setdefault("access", [])
    if not isinstance(access, list) or not all(isinstance(x, str) and
            (x in wallet.EXPANSIONS or x in wallet.SEASONS) for x in access):
        return "Invalid content selection", 400
    bids, checked = wallet.prices()
    summary = plan(data, bids, seasonal(), data["gifts"], data["agents"], data["reserve"], focus)
    return render_template("_wallet_plan.html", **summary, checked=checked, money=money)
