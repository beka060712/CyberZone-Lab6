"""Record real SQLite CRUD and failed-transaction evidence in a disposable DB."""
import json
import sqlite3
import sys
import tempfile
from dataclasses import asdict, replace
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from cyberzone.sqlite_repository import SQLiteRepository
from cyberzone.mock_data import seed
from cyberzone.models import Computer

with tempfile.TemporaryDirectory(prefix='cyberzone-lab8-') as directory:
    path = Path(directory)/'evidence.sqlite3'
    repo = SQLiteRepository(path, lambda: seed(datetime(2026,12,8,12,0)))
    trace = []
    # Enable tracing after seed insertion, so password hashes are never recorded.
    repo.db.set_trace_callback(trace.append)
    result = {'tables':[r[0] for r in repo.db.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")],
        'foreign_keys':repo.db.execute('PRAGMA foreign_keys').fetchone()[0]}
    with repo.atomic():
        repo.pcs.add(31, Computer(31,'LAB8-SQL-PC','VIP',32))
        result['insert_read'] = asdict(repo.pcs.one(31))
        repo.pcs.update(31,replace(repo.pcs.one(31),ram=64))
        result['update_read'] = asdict(repo.pcs.one(31))
        repo.pcs.remove(31)
    result['delete_remaining'] = repo.db.execute('SELECT COUNT(*) FROM computers WHERE id=31').fetchone()[0]
    before = asdict(repo.pcs.one(19))
    try:
        with repo.atomic():
            repo.pcs.update(19,replace(repo.pcs.one(19),ram=128))
            repo.db.execute('INSERT INTO computers(zone,ram) VALUES (?,?)',('VIP',32))
    except sqlite3.IntegrityError as error:
        result['expected_error'] = str(error)
    result['rollback'] = {'before':before,'after':asdict(repo.pcs.one(19)),
                          'unchanged':before == asdict(repo.pcs.one(19))}
    result['integrity_check'] = repo.db.execute('PRAGMA integrity_check').fetchone()[0]
    result['foreign_key_check'] = [list(r) for r in repo.db.execute('PRAGMA foreign_key_check')]
    repo.close()
    reopened = SQLiteRepository(path,lambda: (_ for _ in ()).throw(AssertionError('must not reseed')))
    result['reopen'] = {'computers':len(reopened.pcs.all()),'computer_19_ram':reopened.pcs.one(19).ram}
    reopened.close()
    result['sql_trace'] = trace
    destination = ROOT/'docs/lab8/verification/database.json'
    destination.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print('CRUD, NOT NULL rollback, integrity and reopen evidence saved.')
