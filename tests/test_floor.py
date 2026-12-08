from datetime import datetime

import pytest


SLOT = {"zone": "VIP", "date": "2026-11-03", "time": "18:00", "minutes": 60}
BOOK = {"pc": "19", "date": SLOT["date"], "time": SLOT["time"], "tariff": "3"}


def test_t39_live_counts(client, app):
    result = client.get("/floor/live")
    assert result.headers["Cache-Control"] == "no-store"
    live = result.get_json()
    assert (live["total"], live["free"], live["playing"]) == (30, 26, 1)
    assert live["zones"]["Standard"] == {
        "total": 16,
        "free": 14,
        "example": "Standard-01",
    }
    app.extensions["club"].pcs[1].ready = False
    updated = client.get("/floor/live").get_json()
    assert updated["free"] == 25
    assert updated["zones"]["Standard"]["example"] == "Standard-03"


def test_t40_map_matches_booking(client, app, login, post):
    def selected(pc, time):
        return client.get("/seats", query_string={**SLOT, "pc": pc, "time": time}).text

    # Начальная бронь VIP-01 занимает 17:58–18:58, VIP-08 на ремонте.
    assert 'id="seat-dialog"' not in selected(17, "18:00")
    assert 'id="seat-dialog"' in selected(17, "18:58")
    assert 'id="seat-dialog"' not in selected(24, "18:58")
    assert 'id="seat-dialog"' in selected(19, "18:00")
    login("arman")
    assert post("/book", BOOK).status_code == 302
    login()
    club = app.extensions["club"]
    original = club.balance(1)
    assert post("/book", BOOK).status_code == 422
    assert club.balance(1) == original
    assert 'id="seat-dialog"' not in selected(19, "18:00")


def test_t41_guest_to_confirm(site, app):
    expect = pytest.importorskip("playwright.sync_api").expect
    page, _, shot = site
    page.goto("/")
    expect(page.locator(".phone-shell")).to_be_visible()
    page.locator(".phone-list a").filter(has_text="VIP").click()
    page.locator("input[name=date]").fill(SLOT["date"])
    page.locator("input[name=time]").fill(SLOT["time"])
    page.get_by_role("button", name="Бос орындарды көрсету").click()
    expect(page.locator("#seat-17")).to_contain_text("Бос емес")
    shot("23-floor-map")
    page.get_by_role("link", name="VIP-03 · Бос", exact=True).click()
    dialog = page.get_by_role("dialog")
    expect(dialog).to_contain_text("18:00 – 19:00")
    assert dialog.locator(".qr-tile img").evaluate(
        "im => im.complete && im.naturalWidth > 0"
    )
    shot("24-floor-qr")
    page.get_by_role("link", name="Бронь жасау үшін кіру").click()
    page.locator("[name=email]").fill("player@club.test")
    page.locator("[name=password]").fill("CyberZone5!")
    page.get_by_role("button", name="Кіру", exact=True).click()
    expect(dialog).to_contain_text("VIP-03")
    assert len(app.extensions["club"].bookings) == 4
    page.get_by_role("button", name="Броньды растау").click()
    expect(page.locator(".notice")).to_contain_text("№5 бронь жасалды")
    expect(page.locator(".sidecard")).to_contain_text("8 100 ₸")


def test_t42_phone_screen_and_keyboard(site):
    expect = pytest.importorskip("playwright.sync_api").expect
    page, _, shot = site
    for width in (390, 768, 1440):
        page.set_viewport_size({"width": width, "height": 900})
        page.goto("/")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        if width == 390:
            shot("21-home-phone")
        if width == 1440:
            page.locator("#zones").scroll_into_view_if_needed()
            shot("22-home-zones")
        page.goto("/seats?zone=Bootcamp")
        page.get_by_role("link", name="Bootcamp-01 · Бос").click()
        expect(page.get_by_role("dialog")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.keyboard.press("Escape")
        expect(page.get_by_role("dialog")).to_have_count(0)


def test_t43_boundaries_and_read_only(client, app, login):
    for params in (
        {"date": "invalid"},
        {"time": "25:60"},
        {"minutes": "7"},
        {"date": "2025-11-01"},
    ):
        assert client.get("/seats", query_string={**SLOT, **params}).status_code == 422
    assert client.get("/seats?zone=UNKNOWN").status_code == 404
    app.config["CLOCK"] = lambda: datetime(2026, 11, 2, 23, 59)
    html = client.get("/seats").text
    assert 'value="2026-11-03"' in html and 'value="00:00"' in html
    for role in ("boss", "admin"):
        login(role)
        view = client.get("/seats", query_string={**SLOT, "pc": 19})
        assert (
            view.status_code == 200
            and "Бронь жасау ойыншы аккаунтына қолжетімді" in view.text
        )
        assert "Броньды растау" not in view.text
