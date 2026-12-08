"""Versioned JSON API with session authentication, role checks and CSRF."""
from dataclasses import asdict
from datetime import datetime
import secrets
from flask import Blueprint, g, jsonify, request, session, abort
from werkzeug.exceptions import BadRequest
from .common import services
from .business.dto import ComputerInput, BookRequest
from .business.errors import BusinessError, InvalidRequest

bp = Blueprint('api8', __name__, url_prefix='/api/v1')


def body():
    if not request.is_json:
        raise InvalidRequest('json', 'JSON пішімін қолданыңыз.')
    try:
        value = request.get_json()
    except BadRequest:
        raise InvalidRequest('json', 'JSON пішімі жарамсыз.') from None
    if not isinstance(value, dict) or not value:
        raise InvalidRequest('json', 'JSON объектісі бос болмауы керек.')
    return value


def string(data, key, default=None):
    value = data.get(key, default)
    if not isinstance(value, str):
        raise InvalidRequest('field', f'{key}: мәтін қажет.')
    return value


def integer(data, key):
    value = data.get(key)
    if type(value) is not int:
        raise InvalidRequest('field', f'{key}: бүтін сан қажет.')
    return value


def actor():
    if g.user is None:
        abort(401)
    return g.user


def public_user(user):
    return dict(id=user.id,name=user.name,email=user.email,role=user.role,zone=user.zone)


def record(value):
    return {k:v.isoformat() if isinstance(v,datetime) else v for k,v in asdict(value).items()}


@bp.get('/health')
def health():
    return jsonify(status='ok',version='lab8')


@bp.get('/csrf')
def csrf():
    return jsonify(csrf_token=session['csrf'])


@bp.post('/auth/login')
def login():
    data = body()
    try:
        user = services().accounts.authenticate(string(data,'email'),string(data,'password'))
    except BusinessError as error:
        if error.code == 'credentials':
            return jsonify(error='credentials',message=str(error)),401
        raise
    session.clear()
    session['uid'],session['csrf'] = user.id,secrets.token_urlsafe(24)
    return jsonify(user=public_user(user),csrf_token=session['csrf'])


@bp.post('/auth/logout')
def logout():
    actor()
    session.clear()
    return jsonify(status='signed_out')


@bp.post('/users')
def register():
    data = body()
    user = services().accounts.register(*(string(data,k) for k in ('name','email','password','confirm')))
    return jsonify(user=public_user(user)),201


@bp.get('/users/<int:uid>')
def user_detail(uid):
    current = actor()
    if current.id != uid and current.role != 'admin':
        abort(403)
    return jsonify(user=public_user(services().accounts.repo.users.one(uid)))


@bp.get('/computers')
def computers():
    rows = services().query.search(request.args.get('q',''),'','',0,None,'name',False)
    return jsonify(items=[record(pc) for pc in rows],count=len(rows))


@bp.get('/computers/<int:pid>')
def computer(pid):
    return jsonify(item=record(services().query.computer(pid)))


def computer_input():
    data = body()
    ready = data.get('ready',True)
    if type(ready) is not bool:
        raise InvalidRequest('field','ready: логикалық мән қажет.')
    return ComputerInput(string(data,'name'),string(data,'zone'),integer(data,'ram'),
                         ready,string(data,'note',''))


@bp.post('/computers')
def create_computer():
    user = actor()
    return jsonify(item=record(services().stock.save(user,None,computer_input()))),201


@bp.put('/computers/<int:pid>')
def update_computer(pid):
    user = actor()
    return jsonify(item=record(services().stock.save(user,pid,computer_input())))


@bp.delete('/computers/<int:pid>')
def delete_computer(pid):
    services().stock.delete(actor(),pid)
    return '',204


@bp.post('/bookings')
def create_booking():
    user,data = actor(),body()
    result = services().bookings.create(user,BookRequest(integer(data,'pc_id'),integer(data,'tariff_id'),
                                                        string(data,'date'),string(data,'time')))
    return jsonify(item=record(result)),201


@bp.get('/bookings/<int:bid>')
def booking_detail(bid):
    return jsonify(item=record(services().bookings.detail(actor(),bid)))


@bp.post('/wallet/topups')
def topup():
    user,data = actor(),body()
    changed = services().wallet.top_up(user,integer(data,'amount'),string(data,'receipt'))
    return jsonify(changed=changed,balance=services().wallet.repo.balance(user.id))
