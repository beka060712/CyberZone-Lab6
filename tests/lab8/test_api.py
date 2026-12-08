import pytest

ITEM = dict(name='LAB8-PC',zone='VIP',ram=32,ready=True,note='API integration')


def test_api_get_200(api):
    response = api.send('GET','/api/v1/computers')
    assert response.status_code == 200 and response.json()['count'] == 30


def test_api_post_201(api,sql_app):
    api.login()
    response = api.send('POST','/api/v1/computers',json=ITEM)
    assert response.status_code == 201
    assert sql_app.extensions['repository'].pcs.one(response.json()['item']['id']).name == ITEM['name']


def test_api_put_200(api):
    api.login()
    response = api.send('PUT','/api/v1/computers/19',json={**ITEM,'name':'VIP-03','ram':64})
    assert response.status_code == 200
    assert api.send('GET','/api/v1/computers/19').json()['item']['ram'] == 64


def test_api_delete_204(api):
    api.login()
    key = api.send('POST','/api/v1/computers',json=ITEM).json()['item']['id']
    assert api.send('DELETE',f'/api/v1/computers/{key}').status_code == 204
    assert api.send('GET',f'/api/v1/computers/{key}').status_code == 404


def test_api_empty_400(api):
    api.login()
    assert api.send('POST','/api/v1/computers',json={}).status_code == 400


def test_api_malformed_json_400(api):
    api.login()
    response = api.send('POST','/api/v1/computers',data='{"name":',
                        headers={'Content-Type':'application/json','X-CSRF-Token':api.token})
    assert response.status_code == 400 and response.json()['error'] == 'json'


def test_api_missing_user_404(api):
    api.login()
    assert api.send('GET','/api/v1/users/99999').status_code == 404


@pytest.mark.parametrize('ram,expected',[(4,201),(256,201),(3,400),(257,400),(True,400)])
def test_api_ram_boundaries(api,ram,expected):
    api.login()
    assert api.send('POST','/api/v1/computers',json={**ITEM,'ram':ram}).status_code == expected


def test_api_booking_and_payment(api,sql_app):
    api.login('player')
    repo = sql_app.extensions['repository']
    before = repo.balance(1)
    payload = dict(pc_id=19,tariff_id=3,date='2026-12-09',time='18:00')
    response = api.send('POST','/api/v1/bookings',json=payload)
    assert response.status_code == 201
    assert repo.balance(1) == before-1500
    assert api.send('POST','/api/v1/bookings',json=payload).status_code == 400
    assert repo.balance(1) == before-1500


def test_api_repeated_topup(api):
    api.login('player')
    payload = {'amount':500,'receipt':'e'*32}
    first = api.send('POST','/api/v1/wallet/topups',json=payload).json()
    again = api.send('POST','/api/v1/wallet/topups',json=payload).json()
    assert first['changed'] and not again['changed'] and first['balance'] == again['balance']
