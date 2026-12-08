from datetime import timedelta
from urllib.parse import urlsplit

import segno
from flask import (
    Blueprint,
    abort,
    current_app,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from .business.errors import BusinessError
from .common import data, integer, lookup, services

bp = Blueprint("floor", __name__)


@bp.get("/floor/live")
def live():
    payload = services().query.live()
    return payload, {"Cache-Control": "no-store"}


@bp.get("/seats")
def seats():
    club = data()
    now = current_app.config["CLOCK"]()
    # Предлагаем ближайшую будущую четверть часа, в том числе после полуночи.
    suggested = now.replace(second=0, microsecond=0) + timedelta(
        minutes=15 - now.minute % 15
    )
    day = request.args.get("date", suggested.strftime("%Y-%m-%d"))
    clock = request.args.get("time", suggested.strftime("%H:%M"))
    zone = request.args.get("zone", "Standard")
    if zone not in club.zones:
        abort(404)
    station = (
        lookup(club.pcs, request.args.get("station", type=int))
        if "station" in request.args
        else None
    )
    if station and station.zone != zone:
        abort(404)
    durations = sorted({t.minutes for t in club.tariffs.values() if t.zone == zone})
    minutes = integer(request.args.get("minutes", "60"), 1, 1440)
    error, end, counts, busy, plan = "", None, {}, set(), None
    try:
        plan, end, busy, counts = services().query.schedule(zone, day, clock, minutes)
    except BusinessError as exc:
        if exc.status != 422:
            raise
        error = str(exc)
    pcs = sorted((p for p in club.pcs.values() if p.zone == zone), key=lambda p: p.name)
    selected = None
    selection_error = ""
    if "pc" in request.args and not error:
        pc = club.pcs.get(integer(request.args["pc"], 1, 999999999))
        if pc and pc.zone == zone and pc.ready and pc.id not in busy:
            selected = pc
        else:
            selection_error = "Таңдалған орын бұл уақытқа қолжетімсіз. Картадан басқа компьютерді таңдаңыз."
    query = {"zone": zone, "date": day, "time": clock, "minutes": minutes}
    share_qr = ""
    is_local = (urlsplit(request.host_url).hostname or "").lower() in {
        "localhost",
        "127.0.0.1",
        "::1",
        "0.0.0.0",  # nosec B104: hostname classification for QR content, not a socket bind
    }
    if selected:
        selection = dict(query, pc=selected.id)
        if request.args.get("signin") == "1" and g.user is None:
            # После входа используем только заново проверяемые параметры, а не внешний URL.
            session["seat_choice"] = selection
            return redirect(url_for("auth.login"))
        address = url_for("floor.seats", **selection, _external=True)
        ticket = f"CyberZone · {selected.name}\n{day} {clock} – {end:%H:%M} (UTC+5)\n{minutes} мин · {plan.price} KZT\nБронь таңдалды. Төлем жасалмаған."
        share_qr = segno.make_qr(
            ticket if is_local else address, encoding="utf-8", eci=is_local
        ).svg_data_uri(scale=4, light="white")
    return render_template(
        "seats.html",
        zone=zone,
        day=day,
        clock=clock,
        minutes=minutes,
        durations=durations,
        station=station,
        plan=plan,
        end=end,
        counts=counts,
        pcs=pcs,
        busy=busy,
        selected=selected,
        query=query,
        error=error,
        selection_error=selection_error,
        share_qr=share_qr,
        is_local=is_local,
    ), 422 if error else 200
