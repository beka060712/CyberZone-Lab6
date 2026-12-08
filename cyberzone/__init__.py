import os
import secrets
from pathlib import Path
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
    jsonify,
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
        SESSION_COOKIE_HTTPONLY=True,
        DATABASE_PATH=os.getenv("CYBERZONE_DB"),
    )
    app.config.update(config or {})
    app.session_interface = ClubSessionInterface()
    repo = app.config.get("REPOSITORY")
    if repo is None:
        club = seed(app.config["CLOCK"]())
        if app.config.get("TESTING") and not app.config.get("DATABASE_PATH"):
            repo = MemoryRepository(club)
            app.extensions["club"] = club
        else:
            from .sqlite_repository import SQLiteRepository
            path = app.config.get("DATABASE_PATH") or Path(app.instance_path) / "cyberzone.sqlite3"
            repo = SQLiteRepository(path, lambda: club)
    app.extensions["repository"] = repo
    events = app.config.get("EVENTS")
    if events is None:
        events = Journal(app.config.get("LOG_DIR", app.instance_path))
    services = assemble(repo, lambda: app.config["CLOCK"](), events)
    app.extensions["services"] = services
    from . import accounts, catalog, floor, player, staff, api

    for mod in (accounts, catalog, floor, player, staff, api):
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
        api_request = request.path.startswith("/api/v1/")
        if api_request and request.method in {"POST", "PUT", "DELETE", "PATCH"} and g.user is None and request.endpoint not in {"api8.login", "api8.register"}:
            abort(401)
        if request.method in {"POST", "PUT", "DELETE", "PATCH"} and not secrets.compare_digest(
            (request.headers.get("X-CSRF-Token", "") if api_request else request.form.get("_csrf", "")).encode(), session["csrf"].encode()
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
        if request.path.startswith("/api/v1/"):
            response.cache_control.no_store = True
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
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
        if request.path.startswith("/api/v1/"):
            return jsonify(error=err.code, message=str(err)), 400 if err.status == 422 else err.status
        return render_template(
            "error.html", code=err.status, message=str(err)
        ), err.status

    @app.errorhandler(500)
    def technical_error(err):
        g.degraded = True
        events.record(
            "ERROR", "http.request", "failed", request.endpoint or "unknown", "internal"
        )
        if request.path.startswith("/api/v1/"):
            return jsonify(error="internal", message="Қызметте қате болды."), 500
        return render_template(
            "error.html", code=500, message="Қызметте қате болды. Кейін қайталаңыз."
        ), 500

    def error_page(err):
        messages = {
            400: "Пішінді қайта ашып, әрекетті қайталаңыз.",
            401: "Жүйеге кіріңіз.",
            403: "Бұл әрекетке рұқсатыңыз жоқ.",
            404: "Сұралған бет немесе жазба табылмады.",
            413: "Жіберілген дерек көлемі тым үлкен.",
            405: "Бұл сұрау әдісіне рұқсат жоқ.",
        }
        if request.path.startswith("/api/v1/"):
            return jsonify(error=str(err.code), message=messages[err.code]), err.code
        return render_template(
            "error.html", code=err.code, message=messages[err.code]
        ), err.code

    for code in (400, 401, 403, 404, 405, 413):
        app.register_error_handler(code, error_page)
    return app
