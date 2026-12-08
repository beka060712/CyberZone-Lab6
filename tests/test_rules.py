from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

FORM = dict(pc="19", tariff="3", date="2026-11-03", time="18:00")


def test_t26_intersection_and_adjacent(app, login, post):
    login()
    assert post("/book", FORM).status_code == 302
    club = app.extensions["club"]
    count, balance = len(club.bookings), club.balance(1)
    login("arman")
    assert post("/book", dict(FORM, time="18:30")).status_code == 422
    assert (
        len(club.bookings) == count
        and club.balance(1) == balance
        and club.balance(4) == 9600
    )
    assert post("/book", dict(FORM, time="19:00")).status_code == 302


def test_t27_insufficient(app, login, post):
    login()
    c = app.extensions["club"]
    c.charge(1, -9000, app.config["CLOCK"]())
    before = (len(c.payments), len(c.bookings))
    result = post("/book", FORM)
    assert result.status_code == 422 and "900 ₸ жетіспейді" in result.text
    assert before == (len(c.payments), len(c.bookings))


def test_t28_past(app, login, post):
    login()
    r = post("/book", dict(FORM, date="2026-11-01"))
    assert r.status_code == 422 and "Келешектегі" in r.text
    assert len(app.extensions["club"].bookings) == 4


def test_t29_privacy(client, login):
    login()
    assert client.get("/bookings/2").status_code == 403
    assert client.get("/bookings/1").status_code == 200
    assert "VIP-02" not in client.get("/account").text


def test_t30_boss_read_only(app, client, login, post):
    login("boss")
    assert client.get("/dashboard").status_code == 200
    for path in (
        "/admin/tariffs/1",
        "/admin/computers/3/edit",
        "/admin/clients/1",
        "/book",
        "/topup",
        "/settings",
    ):
        assert post(path, {"price": "1"}).status_code == 403
    assert app.extensions["club"].tariffs[1].price == 900


def test_t31_player_admin_denied(client, login, post):
    login()
    assert client.get("/admin").status_code == 403
    assert post("/admin/tariffs/1", {"price": "1"}).status_code == 403
    assert post("/admin/computers/new", {"name": "X"}).status_code == 403


def test_t32_wallet_replay(app, login, post):
    login()
    c = app.extensions["club"]
    before = c.balance(1)
    for _ in range(2):
        assert post("/topup", {"amount": "500", "receipt": "a" * 32}).status_code == 302
    assert c.balance(1) == before + 500
    for amount in ["0", "-1", "abc", "2.5", "100001"]:
        assert (
            post("/topup", {"amount": amount, "receipt": "b" * 32}).status_code == 422
        )
    assert c.balance(1) == before + 500


def test_t33_session_states(app, login, post):
    login()
    req = dict(FORM, date="2026-11-02", time="18:00")
    post("/book", req)
    login("admin")
    c = app.extensions["club"]
    b = c.bookings[5]

    def act(name):
        return post(f"/admin/bookings/5/{name}", follow=True)

    act("start")
    assert b.state == "waiting"
    act("confirm")
    assert b.state == "confirmed"
    act("start")
    assert b.state == "confirmed"
    app.config["CLOCK"] = lambda: datetime(2026, 11, 2, 18, 0)
    act("start")
    assert b.state == "active" and b.started.hour == 18
    app.config["CLOCK"] = lambda: datetime(2026, 11, 2, 19, 0)
    act("finish")
    assert b.state == "done" and b.finished.hour == 19
    assert len([p for p in c.payments if p.booking_id == 5]) == 1


def test_t34_tariff_and_client(app, login, post):
    login("admin")
    c = app.extensions["club"]
    assert post("/admin/tariffs/3", {"price": "1700"}).status_code == 302
    assert c.tariffs[3].price == 1700 and c.bookings[4].cost == 1500
    assert post("/admin/clients/1", {"name": "Айдана А."}).status_code == 302
    assert c.users[1].name == "Айдана А."


def test_t35_repair_history(app, login, post):
    login("admin")
    c = app.extensions["club"]
    assert (
        post(
            "/admin/computers/17/edit", dict(name="VIP-01", ram="32", zone="VIP")
        ).status_code
        == 422
    )
    post("/admin/computers/17/delete", {"confirm": "yes"})
    assert c.pcs[17].ready and 17 in c.pcs


def test_t36_concurrent(app):
    club = app.extensions["club"]

    def submit(uid):
        with app.test_client() as client:
            with client.session_transaction() as s:
                s["uid"] = uid
                s["csrf"] = "local-test"
            return client.post("/book", data=dict(FORM, _csrf="local-test")).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        codes = list(pool.map(submit, [1, 4]))
    assert sorted(codes) == [302, 422]
    assert sum(b.pc_id == 19 for b in club.bookings.values()) == 1
    assert len([p for p in club.payments if p.booking_id == 5]) == 1


def test_t37_validation(client, login, post):
    login("admin")
    r = post(
        "/admin/computers/new",
        dict(name="VIP-03", zone="Moon", ram="x", note="a" * 241),
    )
    assert r.status_code == 422
    for key in ("name", "zone", "ram", "note"):
        assert f'id="e-{key}"' in r.text
    assert (
        client.post("/admin/computers/19/delete", data={"confirm": "yes"}).status_code
        == 400
    )


def test_t38_zone_plan(app, login, post):
    login()
    assert post("/book", dict(FORM, tariff="1")).status_code == 422
    assert post("/book", dict(FORM, pc="24")).status_code == 422
    assert len(app.extensions["club"].bookings) == 4
