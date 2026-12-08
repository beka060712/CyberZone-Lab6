import re


def test_t46_local_login_sessions(client):
    first = "http://127.0.0.1:5058"
    second = "http://127.0.0.1:5059"

    def open_form(origin):
        response = client.get("/login", base_url=origin)
        assert response.cache_control.no_store
        return re.search(r'name="_csrf" value="([^"]+)"', response.text)[1]

    def sign_in(origin, role, csrf):
        return client.post(
            "/login",
            base_url=origin,
            data={
                "email": role + "@club.test",
                "password": "CyberZone5!",
                "_csrf": csrf,
            },
        )

    admin_form = open_form(first)
    assert "Set-Cookie" not in client.get("/floor/live", base_url=second).headers
    boss_form = open_form(second)
    assert sign_in(first, "admin", admin_form).location == "/admin"
    assert sign_in(second, "boss", boss_form).location == "/dashboard"
    assert client.get("/admin", base_url=first).status_code == 200
    assert client.get("/dashboard", base_url=second).status_code == 200
    assert client.get("/admin", base_url=second).status_code == 403

    client.delete_cookie("cyberzone6_5058", domain="127.0.0.1")
    expired = sign_in(first, "admin", admin_form)
    assert expired.status_code == 303 and expired.location == "/login"
    assert client.get("/admin", base_url=first).location == "/login"
    assert sign_in(first, "admin", open_form(first)).location == "/admin"
