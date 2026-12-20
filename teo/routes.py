from flask import Blueprint, render_template

from teo.knowledge.festivals import (
    get_current_festival,
    get_next_festival,
)

from teo.knowledge.fish_species import get_fish_species, waypoints
from teo.knowledge.fishing_pools import get_fishing_pools
from teo.knowledge.daily_catch import get_daily_catch

from teo.reasoning.scout import get_daily_recommendation

main = Blueprint("main", __name__)


@main.route("/")
def index():
    """
    Render the TEO dashboard.
    """

    current_festival = get_current_festival()
    next_festival = get_next_festival()

    recommendation = get_daily_recommendation()

    daily_catch = get_daily_catch()

    return render_template(
        "index.html",
        current_festival=current_festival,
        next_festival=next_festival,
        recommendation=recommendation,
        daily_catch=daily_catch,
    )


@main.route("/fishing")
def fishing():
    pools = {p["pool_id"]: p["display_name"] for p in get_fishing_pools()}
    return render_template("fishing.html", species=get_fish_species(), pools=pools, starts=waypoints()["starts"])


@main.get("/daily-catch")
def daily_catch_panel():
    from flask import make_response
    from teo.knowledge.wiki_catches import get_reports
    from teo.reasoning.scout import daily_panel

    response = make_response(render_template("_daily_catch.html", points=waypoints(), **daily_panel(get_reports())))
    response.headers["Cache-Control"] = "no-store"
    return response


@main.get("/market/fishing")
def market():
    from teo.knowledge.market import market_snapshot
    return market_snapshot()
