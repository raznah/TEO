from flask import redirect, Blueprint, jsonify, render_template, request
from .knowledge import activity_catalogue as activities
from .knowledge.festivals import get_current_festival
from .knowledge.wallet import EXPANSIONS, SEASONS
from .reasoning.activities import catalogue
from .wallet_routes import local_only, private

bp = Blueprint('activities', __name__)
bp.before_request(local_only)
bp.after_request(private)


@bp.route('/preferences', methods=['GET', 'POST'])
@bp.route('/activities', methods=['GET', 'POST'])
def page():
    editing = request.path == '/preferences'
    if editing and request.method == 'GET':
        return redirect('/settings#play')
    if request.method == 'POST' and editing:
        try:
            activities.save(activities.validate(request.get_json()))
        except ValueError:
            return jsonify(error='Invalid preference.'), 400
        except OSError:
            return jsonify(error='Could not save your preferences.'), 503
        return jsonify(saved=True)
    try:
        prefs = activities.read()
    except (OSError, ValueError):
        return 'Could not read TEO preferences.json. Check the file or move it aside and reload.', 503
    if request.method == 'GET':
        return render_template('activities.html')
    access = request.get_json()
    if not isinstance(access, list) or not all(isinstance(x, str) and x in EXPANSIONS | SEASONS for x in access):
        return jsonify(error='Invalid access list.'), 400
    cards = catalogue(prefs, access, get_current_festival())
    matches = [c for c in cards if not c['blocked'] and prefs]
    return render_template('_activities.html', cards=cards, matches=matches, prefs=prefs)


@bp.get('/events')
def events():
    from .knowledge.event_timers import TIMERS
    from .knowledge.event_preferences import CONTENT, preferences
    try:
        saved = preferences()
    except OSError:
        saved = {}
    return render_template('events.html', timers=TIMERS, content=CONTENT, saved=saved)


@bp.post('/events/preferences')
def event_preferences():
    from .knowledge.event_preferences import preferences
    changes = request.get_json()
    if not changes:
        return jsonify(error='Missing preferences.'), 400
    try:
        preferences(changes)
    except ValueError:
        return jsonify(error='Invalid event preferences.'), 400
    except OSError:
        return jsonify(error='Cannot save event preferences.'), 503
    return jsonify(saved=True)
