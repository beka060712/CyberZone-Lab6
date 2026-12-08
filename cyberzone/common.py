import re
from functools import wraps
from flask import abort, current_app, flash, g, redirect, request, url_for


def data():
    return services().query.view()


def services():
    return current_app.extensions["services"]


def form_errors(exc):
    if exc.status != 422 or not exc.fields:
        raise exc
    return exc.fields


def access(*roles):
    def decorate(fn):
        @wraps(fn)
        def guarded(*args, **kwargs):
            if g.user is None:
                flash("Жалғастыру үшін жүйеге кіріңіз.", "info")
                return redirect(url_for("auth.login"))
            if g.user.role not in roles:
                abort(403)
            return fn(*args, **kwargs)

        return guarded

    return decorate


def integer(value, minimum, maximum):
    if not re.fullmatch(r"[0-9]{1,9}", str(value)):
        return None
    number = int(value)
    return number if minimum <= number <= maximum else None


def lookup(records, key):
    obj = records.get(key)
    if obj is None:
        abort(404)
    return obj


def field(name):
    return request.form.get(name, "").strip()
