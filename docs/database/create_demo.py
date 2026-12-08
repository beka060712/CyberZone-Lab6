r"""Create and verify the report's standalone SQLite example.

Run from the project directory after installing requirements.txt:
    .\.venv\Scripts\python.exe docs/database/create_demo.py

This is a teaching example, not a Repository adapter for the Flask application.
Existing files are never overwritten. Use --output to choose a fresh location.
"""

import argparse
import json
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

from werkzeug.security import generate_password_hash

ROOT = Path(__file__).resolve().parents[2]


def connect(path):
    db = sqlite3.connect(path, isolation_level=None)
    db.execute('PRAGMA foreign_keys = ON')
    return db


def balance(db, user_id):
    return db.execute(
        'SELECT COALESCE(SUM(amount), 0) FROM payments WHERE user_id = ?',
        (user_id,),
    ).fetchone()[0]


def create_demo(output):
    output.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation protects existing databases, including concurrent runs.
    with output.open('xb'):
        pass
    db = connect(output)
    try:
        db.executescript(Path(__file__).with_name('schema.sql').read_text(encoding='utf-8'))
        now = datetime.now(timezone(timedelta(hours=5))).replace(tzinfo=None, microsecond=0)
        start = now + timedelta(days=1)
        end = start + timedelta(hours=1)
        stamp = now.isoformat()
        db.execute('BEGIN IMMEDIATE')
        try:
            db.execute('INSERT INTO zones VALUES (?, ?)', ('VIP', 'Demo zone'))
            db.execute(
                'INSERT INTO users(id, name, email, password_hash, role) VALUES (?, ?, ?, ?, ?)',
                (1, 'Demo Player', 'demo@club.test', generate_password_hash('DemoOnly123!'), 'player'),
            )
            db.execute(
                'INSERT INTO computers(id, name, zone, ram) VALUES (?, ?, ?, ?)',
                (1, 'VIP-01', 'VIP', 32),
            )
            db.execute('INSERT INTO tariffs VALUES (?, ?, ?, ?, ?)', (1, 'VIP', 'One hour', 60, 1500))
            db.execute(
                'INSERT INTO payments(user_id, amount, at) VALUES (?, ?, ?)', (1, 6000, stamp)
            )
            db.execute('INSERT INTO receipts VALUES (?, ?)', (1, 'a' * 32))
            db.commit()
        except Exception:
            db.rollback()
            raise

        # The example uses known valid demo records. A complete app adapter must
        # retain all BookingService/WalletService validations before these writes.
        db.execute('BEGIN IMMEDIATE')
        try:
            if balance(db, 1) < 1500:
                raise ValueError('Insufficient balance')
            db.execute(
                'INSERT INTO bookings(id, user_id, pc_id, tariff_id, start, end, cost) '
                'VALUES (?, ?, ?, ?, ?, ?, ?)',
                (1, 1, 1, 1, start.isoformat(), end.isoformat(), 1500),
            )
            db.execute(
                'INSERT INTO payments(user_id, amount, at, booking_id) VALUES (?, ?, ?, ?)',
                (1, -1500, stamp, 1),
            )
            db.commit()
        except Exception:
            db.rollback()
            raise

        # Check that a duplicate debit fails and earlier changes roll back too.
        db.execute('BEGIN IMMEDIATE')
        try:
            db.execute('INSERT INTO receipts VALUES (?, ?)', (1, 'b' * 32))
            db.execute(
                'INSERT INTO payments(user_id, amount, at, booking_id) VALUES (?, ?, ?, ?)',
                (1, -1500, stamp, 1),
            )
        except sqlite3.IntegrityError:
            db.rollback()
            duplicate_rejected = True
        else:
            db.rollback()
            raise AssertionError('A duplicate booking payment was accepted')
        rollback_verified = db.execute(
            'SELECT COUNT(*) FROM receipts WHERE receipt = ?', ('b' * 32,)
        ).fetchone()[0] == 0
        if not rollback_verified:
            raise AssertionError('Rollback did not restore the earlier state')

        try:
            db.execute(
                'INSERT INTO payments(user_id, amount, at) VALUES (?, ?, ?)', (999, 100, stamp)
            )
        except sqlite3.IntegrityError:
            foreign_key_rejected = True
        else:
            raise AssertionError('An unknown user was accepted')
    finally:
        db.close()

    # A new connection confirms that committed records survived closing the file.
    db = connect(output)
    try:
        tables = [row[0] for row in db.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        )]
        payments = db.execute('SELECT COUNT(*) FROM payments').fetchone()[0]
        bookings = db.execute('SELECT COUNT(*) FROM bookings').fetchone()[0]
        saved_balance = balance(db, 1)
        if len(tables) != 7 or payments != 2 or bookings != 1 or saved_balance != 4500:
            raise AssertionError('Unexpected persisted demo state')
        if db.execute('PRAGMA foreign_key_check').fetchall():
            raise AssertionError('Foreign key integrity check failed')
        return {
            'sqlite_version': sqlite3.sqlite_version,
            'tables': tables,
            'booking_count': bookings,
            'payment_count': payments,
            'balance_kzt': saved_balance,
            'persistence_after_reopen': True,
            'duplicate_payment_rejected': duplicate_rejected,
            'foreign_key_rejected': foreign_key_rejected,
            'transaction_rollback_verified': rollback_verified,
            'flask_database_adapter_implemented': False,
        }
    finally:
        db.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'instance/cyberzone-demo.sqlite3')
    args = parser.parse_args()
    try:
        result = create_demo(args.output.resolve())
    except FileExistsError:
        parser.exit(2, 'Database already exists. Choose a fresh --output path; no data was overwritten.\n')
    print(json.dumps(result, indent=2))
