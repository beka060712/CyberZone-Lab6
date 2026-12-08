from flask import Blueprint, abort, g, render_template, request

from .common import data, lookup, services

bp = Blueprint("catalog", __name__)


@bp.get("/")
def home():
    hourly = services().query.hourly()
    return render_template(
        "home.html",
        live=services().query.live(),
        hourly=hourly,
    )


@bp.get("/club")
def club_profile():
    club = data()
    station = (
        lookup(club.pcs, request.args.get("station", type=int))
        if "station" in request.args
        else None
    )
    zone = station.zone if station else request.args.get("zone", "Standard")
    if zone not in club.zones:
        abort(404)
    return render_template(
        "club.html",
        station=station,
        zone=zone,
        live=services().query.live(),
        hourly=services().query.hourly(),
    )


@bp.get("/computers")
def computers():
    q = request.args.get("q", "").strip().casefold()
    zone = request.args.get("zone", g.user.zone if g.user else "")
    state = request.args.get("state", "")
    order = request.args.get("sort", "name")
    memory = request.args.get("memory", 0, type=int)
    rates = services().query.hourly()
    ceiling = request.args.get("max_price", type=int)
    rows = services().query.search(
        q, zone, state, memory, ceiling, order, request.args.get("direction") == "desc"
    )
    return render_template(
        "catalog.html", rows=rows, zone=zone, ceiling=ceiling, hourly=rates
    )


@bp.get("/computers/<int:pc_id>")
def detail(pc_id):
    return render_template("detail.html", pc=services().query.computer(pc_id))
