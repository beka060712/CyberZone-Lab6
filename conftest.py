import os
from datetime import datetime
from pathlib import Path
from threading import Thread

import pytest
from werkzeug.serving import make_server
from cyberzone import create_app


def pytest_addoption(parser):
    parser.addoption('--lab8-evidence', default=None, help='Save real HTTP request/response evidence')
    parser.addoption(
        "--screens", default=None, help="Браузер скриншоттарын сақтайтын бума"
    )


@pytest.fixture
def app():
    return create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-only",
            "CLOCK": lambda: datetime(2026, 11, 2, 17, 58),
        }
    )


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def post(client):
    def submit(path, values=None, follow=False):
        client.get("/")
        with client.session_transaction() as session:
            token = session["csrf"]
        return client.post(
            path, data={**(values or {}), "_csrf": token}, follow_redirects=follow
        )

    return submit


@pytest.fixture
def login(post):
    def sign_in(role="player"):
        return post(
            "/login", {"email": role + "@club.test", "password": "CyberZone5!"}, True
        )

    return sign_in


@pytest.fixture(scope="session")
def browser():
    pw = pytest.importorskip("playwright.sync_api")
    with pw.sync_playwright() as driver:
        paths = [
            os.environ.get("CYBERZONE_BROWSER", ""),
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        ]
        exe = next((p for p in paths if p and Path(p).is_file()), None)
        browser = driver.chromium.launch(executable_path=exe)
        yield browser
        browser.close()


@pytest.fixture
def site(app, browser, request):
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    page = browser.new_page(
        viewport={"width": 1280, "height": 850}, locale="kk-KZ", base_url=base
    )
    page.set_default_timeout(4500)

    def sign_in(role="player"):
        page.goto("/login")
        page.locator("[name=email]").fill(role + "@club.test")
        page.locator("[name=password]").fill("CyberZone5!")
        page.get_by_role("button", name="Кіру", exact=True).click()

    def shot(name):
        dest = request.config.getoption("--screens")
        if dest:
            directory = Path(dest)
            directory.mkdir(exist_ok=True, parents=True)
            page.screenshot(
                path=str(directory / (name + ".png")), animations="disabled"
            )

    try:
        yield page, sign_in, shot
    finally:
        page.close()
        server.shutdown()
        server.server_close()
        thread.join()
