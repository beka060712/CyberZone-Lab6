import sqlite3
from pathlib import Path
import pytest


@pytest.mark.parametrize('password',['','12345678','abcdefgh'])
def test_security_weak_password(api,password):
    response = api.send('POST','/api/v1/users',json={
        'name':'New Player','email':'new@club.test','password':password,'confirm':password})
    assert response.status_code == 400


def test_security_wrong_login(api):
    response = api.send('POST','/api/v1/auth/login',json={'email':'player@club.test','password':'Incorrect88'})
    assert response.status_code == 401
    assert api.send('GET','/api/v1/users/1').status_code == 401


def test_security_unauthorized_401(api):
    assert api.send('DELETE','/api/v1/computers/19').status_code == 401


def test_security_player_admin_403(api):
    api.login('player')
    assert api.send('DELETE','/api/v1/computers/19').status_code == 403


def test_security_user_privacy(api):
    api.login('player')
    assert api.send('GET','/api/v1/users/4').status_code == 403
    assert api.send('GET','/api/v1/bookings/2').status_code == 403


def test_security_csrf_on_put_delete(api):
    api.login()
    assert api.send('DELETE','/api/v1/computers/19',headers={}).status_code == 400
    assert api.send('PUT','/api/v1/computers/19',headers={},json={}).status_code == 400


def test_security_sensitive_errors_and_logs(api,sql_app,monkeypatch):
    api.login('player')
    def broken(*args):
        raise sqlite3.IntegrityError('PRIVATE_DATABASE_MARKER')
    monkeypatch.setattr(sql_app.extensions['repository'],'charge',broken)
    response = api.send('POST','/api/v1/wallet/topups',json={'amount':500,'receipt':'c'*32})
    assert response.status_code == 503
    text = response.text + (Path(sql_app.config['LOG_DIR'])/'events.log').read_text(encoding='utf-8')
    for secret in ('PRIVATE_DATABASE_MARKER','CyberZone5!',api.token,'password_hash'):
        assert secret not in text


def test_security_parameterized_sql(api,sql_app):
    api.login()
    name = "PC'); DROP TABLE users;--"
    response = api.send('POST','/api/v1/computers',json={'name':name,'zone':'VIP','ram':32})
    assert response.status_code == 201
    assert len(sql_app.extensions['repository'].users.all()) == 4
    assert response.json()['item']['name'] == name


def test_security_html_escaping(api):
    api.login()
    name = '<img src=x onerror=alert(1)>'
    key = api.send('POST','/api/v1/computers',json={'name':name,'zone':'VIP','ram':32}).json()['item']['id']
    response = api.send('GET',f'/computers/{key}')
    assert response.status_code == 200
    assert name not in response.text and '&lt;img' in response.text


def test_security_headers_and_no_hash(api):
    response = api.login('player')
    assert 'password_hash' not in response.text
    assert response.headers['X-Content-Type-Options'] == 'nosniff'
    assert response.headers['X-Frame-Options'] == 'DENY'
    assert 'HttpOnly' in response.headers['Set-Cookie']
