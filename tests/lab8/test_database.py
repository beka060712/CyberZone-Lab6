import sqlite3
from dataclasses import replace
import pytest
from cyberzone.sqlite_repository import SQLiteRepository
from cyberzone.models import Computer
from cyberzone.business.dto import BookRequest
from cyberzone.business.errors import ServiceFailure


def test_db_crud(sql_app):
    repo = sql_app.extensions['repository']
    with repo.atomic():
        repo.pcs.add(31,Computer(31,'SQL-PC','VIP',32))
        assert repo.pcs.one(31).ram == 32
        repo.pcs.update(31,replace(repo.pcs.one(31),ram=64))
        assert repo.pcs.one(31).ram == 64
        repo.pcs.remove(31)
    assert len(repo.pcs.all()) == 30


def test_db_not_null_rolls_back(sql_app):
    repo = sql_app.extensions['repository']
    before = repo.pcs.one(19)
    with pytest.raises(sqlite3.IntegrityError):
        with repo.atomic():
            repo.pcs.update(19,replace(before,ram=64))
            repo.db.execute('INSERT INTO computers(zone,ram) VALUES (?,?)',('VIP',32))
    assert repo.pcs.one(19) == before
    assert repo.db.execute('PRAGMA foreign_key_check').fetchall() == []


def test_db_reopen_persists(sql_app):
    repo = sql_app.extensions['repository']
    with repo.atomic():
        repo.pcs.update(19,replace(repo.pcs.one(19),ram=128))
    def should_not_seed():
        raise AssertionError('Existing database must not be re-seeded')
    second = SQLiteRepository(sql_app.config['DATABASE_PATH'],should_not_seed)
    try:
        assert second.pcs.one(19).ram == 128
        assert len(second.users.all()) == 4
    finally:
        second.close()


def test_db_foreign_key(sql_app):
    repo = sql_app.extensions['repository']
    with pytest.raises(sqlite3.IntegrityError):
        with repo.atomic():
            repo.charge(999,100,sql_app.config['CLOCK']())


def test_db_nested_payment_rollback(sql_app,monkeypatch):
    repo = sql_app.extensions['repository']
    service = sql_app.extensions['services']
    original = repo.charge
    before = repo.balance(1),len(repo.bookings.all()),len(repo.payments())
    def fail(*args):
        original(*args)
        raise sqlite3.IntegrityError('PRIVATE_DATABASE_MARKER')
    monkeypatch.setattr(repo,'charge',fail)
    with pytest.raises(ServiceFailure):
        service.bookings.create(repo.users.one(1),BookRequest(19,3,'2026-12-09','18:00'))
    assert (repo.balance(1),len(repo.bookings.all()),len(repo.payments())) == before
    assert not repo.db.in_transaction and repo.depth == 0


def test_db_tariff_update_persists(sql_app):
    repo = sql_app.extensions['repository']
    sql_app.extensions['services'].stock.price(repo.users.one(2),3,1700)
    assert repo.db.execute('SELECT price FROM tariffs WHERE id=3').fetchone()[0] == 1700
    assert repo.bookings.one(4).cost == 1500


def test_db_ids_not_reused(sql_app):
    repo = sql_app.extensions['repository']
    with repo.atomic():
        repo.pcs.add(31,Computer(31,'LAST-PC','VIP',32))
        repo.pcs.remove(31)
        assert repo.new_pc_id() == 32
