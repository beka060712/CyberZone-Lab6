import os
import secrets
from flask import (
    Flask,
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask.sessions import SecureCookieSessionInterface
from .models import ROLES, STATES, local_now
from .mock_data import seed
from .memory import MemoryRepository
from .audit import Journal
from .services import assemble
from .business.errors import BusinessError, Missing


class ClubSessionInterface(SecureCookieSessionInterface):
    def get_cookie_name(self, app):
        # Браузер отправляет cookie на все порты одного хоста.
        return f"{super().get_cookie_name(app)}_{request.environ['SERVER_PORT']}"


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.getenv("CYBERZONE_KEY") or secrets.token_hex(32),
        MAX_CONTENT_LENGTH=64 * 1024,
        CLOCK=local_now,
        SESSION_COOKIE_NAME="cyberzone6",
        SESSION_COOKIE_SAMESITE="Lax",
    )
    app.config.update(config or {})
    app.session_interface = ClubSessionInterface()
    repo = app.config.get("REPOSITORY")
    if repo is None:
        club = seed(app.config["CLOCK"]())
        repo = MemoryRepository(club)
        app.extensions["club"] = club
    events = app.config.get("EVENTS")
    if events is None:
        events = Journal(app.config.get("LOG_DIR", app.instance_path))
    services = assemble(repo, lambda: app.config["CLOCK"](), events)
    app.extensions["services"] = services
    from . import accounts, catalog, floor, player, staff

    for mod in (accounts, catalog, floor, player, staff):
        app.register_blueprint(mod.bp)

    @app.before_request
    def prepare():
        if request.endpoint == "static":
            return
        # Один процесс прототипа обслуживает единый согласованный снимок данных.
        g.read_scope = repo.read()
        g.read_scope.__enter__()
        if request.endpoint == "floor.live":
            return
        g.user = None
        if session.get("uid") is not None:
            try:
                g.user = repo.users.one(session["uid"])
            except Missing:
                session.pop("uid", None)
        session.setdefault("csrf", secrets.token_urlsafe(24))
        if request.method == "POST" and not secrets.compare_digest(
            request.form.get("_csrf", "").encode(), session["csrf"].encode()
        ):
            if request.endpoint == "auth.login":
                flash(
                    "Кіру беті жаңартылды. Поштаңыз бен құпиясөзіңізді қайта енгізіңіз.",
                    "warning",
                )
                return redirect(url_for("auth.login"), code=303)
            abort(400)

    @app.after_request
    def login_cache(response):
        if request.endpoint == "auth.login":
            response.cache_control.no_store = True
        return response

    @app.teardown_request
    def unlock(error):
        scope = g.pop("read_scope", None)
        if scope is not None:
            scope.__exit__(None, None, None)

    @app.context_processor
    def context():
        return dict(
            club=None if g.get("degraded") else services.query.view(),
            roles=ROLES,
            states=STATES,
            now=app.config["CLOCK"](),
            form=request.form,
        )

    app.jinja_env.filters["money"] = lambda v: f"{v:,}".replace(",", " ") + " ₸"
    app.jinja_env.filters["stamp"] = lambda v: (
        v.strftime("%d.%m.%Y · %H:%M") if v else "—"
    )

    @app.errorhandler(BusinessError)
    def business_error(err):
        g.degraded = True
        return render_template(
            "error.html", code=err.status, message=str(err)
        ), err.status

    @app.errorhandler(500)
    def technical_error(err):
        g.degraded = True
        events.record(
            "ERROR", "http.request", "failed", request.endpoint or "unknown", "internal"
        )
        return render_template(
            "error.html", code=500, message="Қызметте қате болды. Кейін қайталаңыз."
        ), 500

    def error_page(err):
        messages = {
            400: "Пішінді қайта ашып, әрекетті қайталаңыз.",
            403: "Бұл әрекетке рұқсатыңыз жоқ.",
            404: "Сұралған бет немесе жазба табылмады.",
            413: "Жіберілген дерек көлемі тым үлкен.",
        }
        return render_template(
            "error.html", code=err.code, message=messages[err.code]
        ), err.code

    for code in (400, 403, 404, 413):
        app.register_error_handler(code, error_page)
    return app
