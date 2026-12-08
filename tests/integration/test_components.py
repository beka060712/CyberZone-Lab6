from unittest.mock import Mock
from cyberzone import create_app
from cyberzone.memory import MemoryRepository
from cyberzone.mock_data import seed
from datetime import datetime

ITEM = dict(name="Team-31", zone="Bootcamp", ram="64", ready="on")
BOOK = dict(pc="19", tariff="3", date="2026-11-03", time="18:00")


def test_i01_create(app, login, post):
    login("admin")
    r = post("/admin/computers/new", ITEM, True)
    assert (
        r.status_code == 200
        and "Team-31" in r.text
        and app.extensions["club"].pcs[31].ram == 64
    )


def test_i02_read(client):
    r = client.get("/computers/19")
    assert r.status_code == 200 and "VIP-03" in r.text and "32 ГБ" in r.text


def test_i03_edit(app, login, post):
    login("admin")
    post("/admin/computers/19/edit", dict(ITEM, name="VIP-03", zone="VIP"))
    assert app.extensions["club"].pcs[19].ram == 64


def test_i04_delete(app, login, post):
    login("admin")
    post("/admin/computers/new", ITEM)
    r = post("/admin/computers/31/delete", {"confirm": "yes"}, True)
    assert r.status_code == 200 and 31 not in app.extensions["club"].pcs


def test_i05_rule(app, login, post):
    login()
    assert post("/book", BOOK).status_code == 302
    before = app.extensions["club"].balance(1)
    r = post("/book", BOOK)
    assert (
        r.status_code == 422
        and "бос емес" in r.text
        and app.extensions["club"].balance(1) == before
    )


def test_i06_quote(client):
    r = client.get("/seats?zone=VIP&date=2026-11-03&time=18:00&minutes=180&pc=19")
    assert r.status_code == 200 and "21:00" in r.text and "3 750 ₸" in r.text


def test_i07_report(client, login):
    login("boss")
    r = client.get("/dashboard?period=day&zone=VIP")
    assert r.status_code == 200 and "1 500 ₸" in r.text and "VIP-02" in r.text


def test_i08_absent(client):
    r = client.get("/computers/999")
    assert r.status_code == 404 and "Жазба табылмады" in r.text


def test_i09_dependency_failure(login, post, app, monkeypatch):
    login()
    s = app.extensions["services"]

    def broken(*args):
        raise OSError("private marker")

    monkeypatch.setattr(s.bookings.repo, "charge", broken)
    r = post("/book", BOOK)
    assert (
        r.status_code == 503
        and "private marker" not in r.text
        and len(app.extensions["club"].bookings) == 4
    )


def test_i10_journal_injection():
    now = datetime(2026, 11, 2, 17, 58)
    repo = MemoryRepository(seed(now))
    sink = Mock()
    app = create_app(
        {"TESTING": True, "CLOCK": lambda: now, "REPOSITORY": repo, "EVENTS": sink}
    )
    client = app.test_client()
    client.get("/login")
    with client.session_transaction() as session:
        token = session["csrf"]
    r = client.post(
        "/login",
        data={"email": "boss@club.test", "password": "CyberZone5!", "_csrf": token},
    )
    assert r.location == "/dashboard"
    events = sink.record.call_args_list
    assert events[-1].args[:3] == ("INFO", "user.login", "done")
    assert events[0].args[3] == events[-1].args[3]
    assert all(
        word not in str(events) for word in ["CyberZone5!", "boss@club.test", token]
    )
