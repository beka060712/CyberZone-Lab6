import secrets
from datetime import timedelta
from flask import (
    Blueprint,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    url_for,
)
from .common import access, field, integer, services, form_errors
from .business.errors import BusinessError
from .business.dto import BookRequest

bp = Blueprint("player", __name__)


@bp.route("/book", methods=["GET", "POST"])
@access("player")
def booking():
    now = current_app.config["CLOCK"]()
    errors = {}
    if request.method == "POST":
        command = BookRequest(
            integer(field("pc"), 1, 999999999),
            integer(field("tariff"), 1, 999999999),
            field("date"),
            field("time"),
        )
        try:
            created = services().bookings.create(g.user, command)
        except BusinessError as exc:
            errors = form_errors(exc)
        else:
            flash(
                f"№{created.id} бронь жасалды. Әкімшінің растауын күтіңіз.", "success"
            )
            return redirect(url_for("player.account"))
    selected = request.form.get("pc", request.args.get("pc", ""), type=int)
    return render_template(
        "book.html",
        errors=errors,
        selected=selected,
        tomorrow=(now + timedelta(days=1)).date(),
    ), 422 if errors else 200


@bp.get("/account")
@access("player")
def account():
    return account_page({})


def account_page(errors):
    bookings = services().bookings.history(g.user)
    payments = services().wallet.statement(g.user)
    return render_template(
        "account.html",
        bookings=bookings,
        payments=payments,
        errors=errors,
        receipt=secrets.token_hex(16),
    )


@bp.post("/topup")
@access("player")
def topup():
    amount = integer(field("amount"), 1, 100000)
    token = field("receipt")
    try:
        charged = services().wallet.top_up(g.user, amount, token)
    except BusinessError as exc:
        return account_page(form_errors(exc)), 422
    if charged:
        flash("Тестік теңгерім толықтырылды.", "success")
    return redirect(url_for("player.account"))


@bp.get("/bookings/<int:booking_id>")
@access("player", "admin")
def details(booking_id):
    b = services().bookings.detail(g.user, booking_id)
    return render_template("booking_detail.html", b=b)
