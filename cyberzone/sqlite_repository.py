"""Relational SQLite repository for the single-process CyberZone lab server."""
from contextlib import contextmanager
from dataclasses import asdict, fields
from datetime import datetime
from pathlib import Path
import sqlite3
from threading import RLock
from .models import User, Zone, Computer, Tariff, Booking, Payment
from .business.errors import BusinessError, Missing

# SQL identifiers come exclusively from these application-owned model definitions.
MODELS = {'users': (User, 'id'), 'zones': (Zone, 'name'),
          'computers': (Computer, 'id'), 'tariffs': (Tariff, 'id'), 'bookings': (Booking, 'id')}
DATE_FIELDS = {'start', 'end', 'started', 'finished', 'at'}


def encode(name, value):
    if isinstance(value, datetime):
        return value.isoformat(timespec='seconds')
    return None if name == 'zone' and value == '' else value


def decode(model, row):
    data = dict(row)
    for name in DATE_FIELDS & data.keys():
        if data[name] is not None:
            data[name] = datetime.fromisoformat(data[name])
    if model is User and data['zone'] is None:
        data['zone'] = ''
    if model is Computer:
        data['ready'] = bool(data['ready'])
    return model(**data)


class SQLiteRecords:
    def __init__(self, repo, table):
        self.repo = repo
        self.model, self.key = MODELS[table]
        self.columns = tuple(f.name for f in fields(self.model))
        # Whitelisted identifiers; every external value is bound with placeholders.
        self.select = f'SELECT * FROM {table}'  # nosec B608
        names, marks = ','.join(self.columns), ','.join('?' for _ in self.columns)
        self.insert = f'INSERT INTO {table} ({names}) VALUES ({marks})'  # nosec B608
        changes = ','.join(f'{k}=?' for k in self.columns if k != self.key)
        self.change = f'UPDATE {table} SET {changes} WHERE {self.key}=?'  # nosec B608
        self.delete = f'DELETE FROM {table} WHERE {self.key}=?'  # nosec B608

    def one(self, key):
        with self.repo.read():
            row = self.repo.db.execute(self.select + f' WHERE {self.key}=?', (key,)).fetchone()
        if row is None:
            raise Missing()
        return decode(self.model, row)

    def all(self):
        with self.repo.read():
            rows = self.repo.db.execute(self.select + f' ORDER BY {self.key}').fetchall()
        return tuple(decode(self.model, row) for row in rows)

    def add(self, key, value):
        data = asdict(value)
        if data[self.key] != key:
            raise BusinessError('record_key', 'Жазба нөмірі сәйкес емес.')
        with self.repo.read():
            self.repo.db.execute(self.insert, tuple(encode(k, data[k]) for k in self.columns))

    def update(self, key, value):
        data = asdict(value)
        if data[self.key] != key:
            raise BusinessError('record_key', 'Жазба нөмірі сәйкес емес.')
        values = tuple(encode(k, data[k]) for k in self.columns if k != self.key) + (key,)
        with self.repo.read():
            if self.repo.db.execute(self.change, values).rowcount != 1:
                raise Missing()

    def remove(self, key):
        with self.repo.read():
            if self.repo.db.execute(self.delete, (key,)).rowcount != 1:
                raise Missing()


class SQLiteRepository:
    def __init__(self, path, seed_factory):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.lock, self.depth = RLock(), 0
        self.db = sqlite3.connect(path, isolation_level=None, check_same_thread=False, timeout=10)
        self.db.row_factory = sqlite3.Row
        self.db.execute('PRAGMA foreign_keys = ON')
        self.db.execute('PRAGMA journal_mode = WAL')
        for name, table in [('users','users'), ('zones','zones'), ('pcs','computers'),
                            ('tariffs','tariffs'), ('bookings','bookings')]:
            setattr(self, name, SQLiteRecords(self, table))
        if self.db.execute('PRAGMA user_version').fetchone()[0] == 0:
            try:
                self.db.executescript(Path(__file__).with_name('schema.sql').read_text(encoding='utf-8'))
                club = seed_factory()
                with self.atomic():
                    for name in ('zones', 'users', 'pcs', 'tariffs', 'bookings'):
                        for key, value in getattr(club, name).items():
                            getattr(self, name).add(key, value)
                    for payment in club.payments:
                        self.charge(payment.user_id, payment.amount, payment.at, payment.booking_id)
                    self.db.execute('PRAGMA user_version = 1')
            except Exception:
                self.db.close()
                raise

    def read(self):
        return self.lock

    @contextmanager
    def atomic(self):
        with self.lock:
            outer, savepoint = self.depth == 0, f'scope_{self.depth}'
            self.db.execute('BEGIN IMMEDIATE' if outer else f'SAVEPOINT {savepoint}')
            self.depth += 1
            try:
                yield
                if outer:
                    self.db.commit()
                else:
                    self.db.execute(f'RELEASE SAVEPOINT {savepoint}')
            except Exception:
                if outer:
                    self.db.rollback()
                else:
                    self.db.execute(f'ROLLBACK TO SAVEPOINT {savepoint}')
                    self.db.execute(f'RELEASE SAVEPOINT {savepoint}')
                raise
            finally:
                self.depth -= 1

    def new_pc_id(self):
        with self.lock:
            return self.db.execute(
                "SELECT MAX(COALESCE((SELECT seq FROM sqlite_sequence WHERE name='computers'),0), "
                'COALESCE((SELECT MAX(id) FROM computers),0)) + 1'
            ).fetchone()[0]

    def payments(self):
        with self.lock:
            return tuple(decode(Payment,r) for r in self.db.execute('SELECT * FROM payments ORDER BY id'))

    def balance(self, uid):
        with self.lock:
            return self.db.execute('SELECT COALESCE(SUM(amount),0) FROM payments WHERE user_id=?',
                                   (uid,)).fetchone()[0]

    def charge(self, uid, amount, at, booking_id=None):
        with self.lock:
            self.db.execute('INSERT INTO payments(user_id,amount,at,booking_id) VALUES (?,?,?,?)',
                            (uid, amount, encode('at',at), booking_id))

    def use_receipt(self, uid, receipt):
        with self.lock:
            return self.db.execute('INSERT OR IGNORE INTO receipts(user_id,receipt) VALUES (?,?)',
                                   (uid,receipt)).rowcount == 1

    def close(self):
        with self.lock:
            self.db.close()
