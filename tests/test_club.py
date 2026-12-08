import pytest


def test_t44_club_booking_and_quick_filters(site):
    expect = pytest.importorskip("playwright.sync_api").expect
    page, _, shot = site
    page.goto("/")
    page.get_by_role("link", name="1 500 ₸/сағ дейін").click()
    expect(page.locator("article.pc")).to_have_count(24)
    expect(page.locator("[name=max_price]")).to_have_value("1500")
    page.goto("/")
    page.locator(".hall-bootcamp a").click()
    expect(page.locator(".profile-price")).to_contain_text("1 800 ₸")
    expect(page.locator(".profile-total")).to_contain_text("26 / 30")
    shot("25-club-booking")
    page.locator(".profile-tariffs").scroll_into_view_if_needed()
    shot("26-club-tariffs")
    page.get_by_role("link", name="VIP аймағына бронь жасау").click()
    expect(page.locator("h1")).to_have_text("VIP")
    for width in (360, 768, 1440):
        page.set_viewport_size({"width": width, "height": 860})
        page.goto("/club")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator(".profile-zones a").filter(has_text="Bootcamp").click()
        expect(page.locator(".profile-price")).to_contain_text("Bootcamp")
        page.locator(".club-book-panel .book-cta").click()
        expect(page.locator("h1")).to_have_text("Bootcamp")


def test_t45_hardware_photos_and_updated_rate(client, app, login, post):
    club = app.extensions["club"]
    catalog = client.get("/computers").text
    assert catalog.count('class="pc-photo pc-photo-card"') == len(club.pcs)
    for pc in club.pcs.values():
        tier = "ultra" if pc.ram >= 64 else ("pro" if pc.ram >= 32 else "core")
        asset = f"/static/photos/pc-{tier}-{1 if pc.id % 2 else 2}.webp"
        assert asset in client.get(f"/computers/{pc.id}").text
        assert client.get(asset).mimetype == "image/webp"
    login("admin")
    post(
        "/admin/computers/19/edit",
        {"name": "VIP-03", "zone": "VIP", "ram": "64", "ready": "on"},
    )
    assert "/static/photos/pc-ultra-1.webp" in client.get("/computers/19").text
    assert post("/admin/tariffs/3", {"price": "1650"}).status_code == 302
    assert "1 650 ₸" in client.get("/club?zone=VIP").text
    assert "<h2>VIP-03</h2>" not in client.get("/computers?max_price=1500").text
    assert client.get("/club?zone=unknown").status_code == 404
    assert client.get("/club?station=9999").status_code == 404
