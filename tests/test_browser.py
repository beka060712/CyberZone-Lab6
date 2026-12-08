import pytest

expect = pytest.importorskip("playwright.sync_api").expect


def test_t01_start(site):
    p, _, _ = site
    assert p.goto("/").ok
    expect(p.locator("html")).to_have_attribute("lang", "kk")


def test_t02_home(site):
    p, _, shot = site
    p.goto("/")
    expect(p.locator("article.zone")).to_have_count(3)
    shot("01-home")


def test_t03_catalog(site):
    p, _, shot = site
    p.goto("/")
    p.get_by_role("navigation", name="Негізгі мәзір").get_by_role("link", name="Компьютерлер", exact=True).click()
    expect(p.locator("article.pc")).to_have_count(30)
    shot("02-catalog")


def test_t04_account(site):
    p, login, shot = site
    login()
    p.get_by_role("link", name="Жеке кабинет").click()
    expect(p.locator("tbody tr")).to_have_count(2)
    shot("03-account")


def test_t05_return_home(site):
    p, _, _ = site
    p.goto("/computers/1")
    p.locator("a.brand").click()
    expect(p).to_have_title("Басты бет · CyberZone")


def test_t06_navigation(site):
    p, login, _ = site
    login()
    p.get_by_role("link", name="Компьютерлер", exact=False).first.click()
    p.locator("article.pc a").first.click()
    p.get_by_role("link", name="Орынды броньдау").click()
    expect(p.locator(".profile-price")).to_contain_text("Bootcamp-01")
    p.locator(".club-book-panel .book-cta").click()
    expect(p.locator(".chosen-station")).to_contain_text("Bootcamp-01")
    p.get_by_role("button", name="Бос орындарды көрсету").click()
    expect(p.get_by_role("dialog")).to_contain_text("Bootcamp-01")


def test_t07_add_form(site):
    p, login, shot = site
    login("admin")
    p.locator(".tabs").get_by_text("Компьютерлер").click()
    p.get_by_role("link", name="Компьютер қосу").click()
    expect(p.get_by_label("Компьютер атауы")).to_be_visible()
    shot("04-new")


def test_t08_empty(site):
    p, _, shot = site
    p.goto("/register")
    p.get_by_role("button", name="Тіркелу").click()
    expect(p.locator(".invalid")).to_have_count(3)
    shot("05-error")


def test_t09_valid(site):
    p, _, _ = site
    p.goto("/register")
    for key, val in dict(
        name="Әлия",
        email="aliya@club.test",
        password="ClubTest88",
        confirm="ClubTest88",
    ).items():
        p.locator(f"[name={key}]").fill(val)
    p.get_by_role("button", name="Тіркелу").click()
    expect(p.locator(".notice")).to_contain_text("Тіркелдіңіз")


def test_t10_invalid_email(site):
    p, _, _ = site
    p.goto("/register")
    p.locator("[name=email]").fill("bad.mail")
    p.get_by_role("button", name="Тіркелу").click()
    expect(p.locator("#e-email")).to_contain_text("name@example.kz")


def test_t11_create_pc(site):
    p, login, _ = site
    login("admin")
    p.goto("/admin/computers/new")
    p.locator("[name=name]").fill("VIP-X")
    p.locator("[name=zone]").select_option("VIP")
    p.get_by_role("button", name="Сақтау").click()
    expect(p.locator("h1")).to_have_text("VIP-X")
    p.goto("/computers?q=VIP-X")
    expect(p.locator("article.pc")).to_have_count(1)


def test_t12_details(site):
    p, _, shot = site
    p.goto("/computers/19")
    expect(p.locator("h1")).to_have_text("VIP-03")
    expect(p.locator(".stats")).to_contain_text("32 ГБ")
    shot("06-detail")


def test_t13_edit(site):
    p, login, _ = site
    login("admin")
    p.goto("/admin/computers/19/edit")
    p.locator("[name=ram]").fill("64")
    p.get_by_role("button", name="Сақтау").click()
    expect(p.locator(".stats")).to_contain_text("64 ГБ")
    p.goto("/computers/20")
    expect(p.locator(".stats")).to_contain_text("32 ГБ")


def test_t14_cancel_edit(site):
    p, login, _ = site
    login("admin")
    p.goto("/admin/computers/19/edit")
    p.locator("[name=name]").fill("Жаңа атау")
    p.once("dialog", lambda d: d.accept())
    p.get_by_role("link", name="Бас тарту").click()
    expect(p.locator("h1")).to_have_text("VIP-03")


def test_t15_delete(site):
    p, login, shot = site
    login("admin")
    p.goto("/computers/19")
    p.get_by_role("button", name="Жою", exact=True).click()
    shot("07-dialog")
    p.get_by_role("button", name="Жоюды растау").click()
    expect(p.locator(".notice")).to_contain_text("жойылды")
    assert p.goto("/computers/19").status == 404


def test_t16_cancel_delete(site):
    p, login, _ = site
    login("admin")
    p.goto("/computers/19")
    p.get_by_role("button", name="Жою", exact=True).click()
    p.get_by_role("button", name="Бас тарту").click()
    expect(p.locator("dialog")).not_to_be_visible()
    assert p.reload().ok


def test_t17_search(site):
    p, _, shot = site
    p.goto("/computers")
    p.locator("[name=q]").fill("ip-03")
    expect(p.locator("article.pc")).to_have_count(1)
    expect(p.locator("article.pc h2")).to_have_text("VIP-03")
    shot("08-search")


def test_t18_empty_results(site):
    p, _, _ = site
    p.goto("/computers?q=X999")
    expect(p.locator("#results")).to_contain_text("Компьютер табылмады")
    p.get_by_role("link", name="Тазарту").click()
    expect(p.locator("article.pc")).to_have_count(30)


def test_t19_filters(site):
    p, _, _ = site
    p.goto("/computers")
    p.locator("[name=zone]").select_option("VIP")
    p.locator("[name=state]").select_option("ready")
    p.locator("[name=direction]").select_option("desc")
    expect(p.locator("article.pc")).to_have_count(7)
    expect(p.locator("article.pc h2").first).to_have_text("VIP-07")
    p.goto("/computers?sort=ram&direction=desc")
    expect(p.locator("article.pc").first).to_contain_text("64 ГБ")


def test_t20_resize(site):
    p, login, shot = site
    login()
    for width, height, slug in [
        (1280, 850, "desktop"),
        (768, 1024, "tablet"),
        (390, 844, "phone"),
    ]:
        p.set_viewport_size({"width": width, "height": height})
        for path in ["/", "/computers", "/book?pc=19", "/account", "/settings"]:
            p.goto(path)
            assert p.evaluate("document.documentElement.scrollWidth <= innerWidth"), (
                path,
                width,
            )
            expect(p.locator("h1")).to_be_visible()
        p.goto("/book?pc=19")
        p.locator("[name=tariff]").select_option("3")
        expect(p.locator("#quote")).to_contain_text("₸")
        shot("09-book-" + slug)
    p.keyboard.press("Tab")
    assert p.evaluate("document.activeElement !== document.body")


def test_t21_book(site):
    p, login, shot = site
    login()
    p.goto("/book?pc=19")
    p.locator("[name=tariff]").select_option("3")
    p.locator("[name=time]").fill("18:00")
    p.get_by_role("button", name="Бронь жасау", exact=True).click()
    expect(p.locator(".notice")).to_contain_text("№5 бронь жасалды")
    expect(p.locator(".sidecard")).to_contain_text("8 100 ₸")
    shot("10-success")


def test_t22_dashboard(site):
    p, login, shot = site
    login("boss")
    expect(p.locator("h1")).to_have_text("Басшы панелі")
    expect(p.locator(".stat").first).to_contain_text("1 500 ₸")
    p.get_by_label("Осы ай", exact=True).check()
    p.get_by_role("button", name="Есепті көрсету").click()
    expect(p.locator("main")).to_contain_text("Standard-01")
    shot("11-dashboard")


def test_t23_admin(site):
    p, login, shot = site
    login("admin")
    p.get_by_role("button", name="Растау", exact=True).click()
    expect(p.locator("tbody")).to_contain_text("Расталды")
    shot("12-admin")


def test_t24_settings(site):
    p, login, shot = site
    login()
    p.goto("/settings")
    p.locator("[name=zone]").select_option("VIP")
    p.get_by_role("button", name="Сақтау").click()
    expect(p.locator(".notice")).to_contain_text("сақталды")
    shot("13-settings")
    p.get_by_role("link", name="Каталогқа өту").click()
    expect(p.locator("article.pc")).to_have_count(8)


def test_t25_login_error(site):
    p, _, shot = site
    p.goto("/login")
    shot("14-login")
    p.locator("[name=email]").fill("player@club.test")
    p.locator("[name=password]").fill("wrong")
    p.get_by_role("button", name="Кіру", exact=True).click()
    expect(p.locator("#e-email")).to_contain_text("тексеріңіз")
