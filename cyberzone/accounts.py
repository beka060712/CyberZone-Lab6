from flask import (
    Blueprint,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from .common import access, field, services, form_errors
from .business.errors import BusinessError

bp = Blueprint("auth", __name__)


@bp.route("/login", methods=["GET", "POST"])
def login():
    errors = {}
    if request.method == "POST":
        try:
            user = services().accounts.authenticate(
                field("email"), request.form.get("password", "")
            )
        except BusinessError as exc:
            errors = form_errors(exc)
        else:
            chosen = session.get("seat_choice")
            session.clear()
            session["uid"] = user.id
            flash("Жүйеге сәтті кірдіңіз.", "success")
            if chosen and user.role == "player":
                return redirect(url_for("floor.seats", **chosen))
            dest = {
                "player": "catalog.home",
                "admin": "staff.desk",
                "boss": "staff.dashboard",
            }
            return redirect(url_for(dest[user.role]))
    return render_template("login.html", errors=errors), 422 if errors else 200


@bp.route("/register", methods=["GET", "POST"])
def register():
    errors = {}
    if request.method == "POST":
        try:
            services().accounts.register(
                field("name"),
                field("email"),
                request.form.get("password", ""),
                request.form.get("confirm", ""),
            )
        except BusinessError as exc:
            errors = form_errors(exc)
        else:
            flash("Тіркелдіңіз. Енді поштаңызбен кіріңіз.", "success")
            return redirect(url_for("auth.login"))
    return render_template("register.html", errors=errors), 422 if errors else 200


@bp.post("/logout")
def logout():
    session.clear()
    flash("Жүйеден шықтыңыз.", "info")
    return redirect(url_for("catalog.home"))


@bp.route("/settings", methods=["GET", "POST"])
@access("player")
def settings():
    errors = {}
    if request.method == "POST":
        try:
            services().accounts.preference(g.user, field("zone"))
        except BusinessError as exc:
            errors = form_errors(exc)
        else:
            flash("Әдепкі аймақ сақталды.", "success")
            return redirect(url_for("auth.settings"))
    return render_template("settings.html", errors=errors), 422 if errors else 200
