from flask import (
    Blueprint,
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    url_for,
)
from .common import access, data, field, integer, lookup, services, form_errors
from .business.errors import BusinessError
from .business.dto import ComputerInput

bp = Blueprint("staff", __name__)


@bp.get("/admin")
@access("admin")
def desk():
    tab = request.args.get("tab", "bookings")
    if tab not in ("bookings", "computers", "tariffs", "clients"):
        abort(404)
    query = request.args.get("q", "").strip().casefold()
    selected_date = request.args.get("date", "")
    bookings = services().bookings.history(g.user, selected_date)
    users = [
        u
        for u in data().users.values()
        if u.role == "player" and query in u.email.casefold()
    ]
    return render_template("admin.html", tab=tab, bookings=bookings, users=users)


@bp.post("/admin/bookings/<int:booking_id>/<action>")
@access("admin")
def session_action(booking_id, action):
    try:
        services().bookings.change_state(g.user, booking_id, action)
        flash("Бронь күйі жаңартылды.", "success")
    except BusinessError as exc:
        if exc.status != 422:
            raise
        flash(str(exc), "warning")
    return redirect(url_for("staff.desk"))


@bp.route("/admin/computers/new", defaults={"pc_id": None}, methods=["GET", "POST"])
@bp.route("/admin/computers/<int:pc_id>/edit", methods=["GET", "POST"])
@access("admin")
def edit_pc(pc_id):
    club = data()
    pc = lookup(club.pcs, pc_id) if pc_id is not None else None
    errors = {}
    if request.method == "POST":
        item = ComputerInput(
            field("name"),
            field("zone"),
            integer(field("ram"), 4, 256),
            field("ready") == "on",
            field("note"),
        )
        try:
            saved = services().stock.save(g.user, pc_id, item)
        except BusinessError as exc:
            errors = form_errors(exc)
        else:
            pc_id = saved.id
            flash("Компьютер деректері сақталды.", "success")
            return redirect(url_for("catalog.detail", pc_id=pc_id))
    return render_template("edit_pc.html", pc=pc, errors=errors), 422 if errors else 200


@bp.post("/admin/computers/<int:pc_id>/delete")
@access("admin")
def delete_pc(pc_id):
    lookup(data().pcs, pc_id)
    if field("confirm") != "yes":
        abort(400)
    try:
        services().stock.delete(g.user, pc_id)
    except BusinessError as exc:
        if exc.status != 422:
            raise
        flash(str(exc), "warning")
        return redirect(url_for("catalog.detail", pc_id=pc_id))
    flash("Компьютер тізімнен жойылды.", "success")
    return redirect(url_for("staff.desk", tab="computers"))


@bp.route("/admin/tariffs/<int:tariff_id>", methods=["GET", "POST"])
@access("admin")
def tariff(tariff_id):
    obj = lookup(data().tariffs, tariff_id)
    errors = {}
    if request.method == "POST":
        price = integer(field("price"), 1, 100000)
        try:
            services().stock.price(g.user, tariff_id, price)
        except BusinessError as exc:
            errors = form_errors(exc)
        else:
            flash("Жаңа баға алдағы броньдарға қолданылады.", "success")
            return redirect(url_for("staff.desk", tab="tariffs"))
    return render_template(
        "tariff.html", obj=obj, errors=errors
    ), 422 if errors else 200


@bp.route("/admin/clients/<int:user_id>", methods=["GET", "POST"])
@access("admin")
def client(user_id):
    u = lookup(data().users, user_id)
    if u.role != "player":
        abort(404)
    errors = {}
    if request.method == "POST":
        try:
            services().accounts.rename(g.user, user_id, field("name"))
        except BusinessError as exc:
            errors = form_errors(exc)
        else:
            flash("Клиенттің аты сақталды.", "success")
            return redirect(url_for("staff.desk", tab="clients"))
    rows = [b for b in data().bookings.values() if b.user_id == u.id]
    return render_template(
        "client.html", obj=u, bookings=rows, errors=errors
    ), 422 if errors else 200


@bp.get("/dashboard")
@access("boss")
def dashboard():
    zone, period = request.args.get("zone", ""), request.args.get("period", "day")
    return render_template(
        "dashboard.html",
        zone=zone,
        period=period,
        **services().query.dashboard(g.user, period, zone),
    )
