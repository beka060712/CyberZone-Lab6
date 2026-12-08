from contextlib import contextmanager
from copy import deepcopy
from .business.errors import BusinessError, Missing


class MemoryRecords:
    def __init__(self, rows):
        self.rows = rows

    def one(self, key):
        try:
            return self.rows[key]
        except KeyError:
            raise Missing() from None

    def all(self):
        return tuple(self.rows.values())

    def add(self, key, value):
        if key in self.rows:
            raise BusinessError("duplicate_id", "Бұл нөмір қолданыста.")
        self.rows[key] = value

    def update(self, key, value):
        self.one(key)
        self.rows[key] = value

    def remove(self, key):
        self.one(key)
        del self.rows[key]


class MemoryRepository:
    def __init__(self, club):
        self.club = club
        for name in ("users", "pcs", "zones", "tariffs", "bookings"):
            setattr(self, name, MemoryRecords(getattr(club, name)))

    def read(self):
        return self.club.lock

    @contextmanager
    def atomic(self):
        # Сохраняем только данные. Один общий замок защищает проверку и запись.
        with self.read():
            before = {k: deepcopy(v) for k, v in vars(self.club).items() if k != "lock"}
            try:
                yield
            except Exception:
                for k, saved in before.items():
                    current = getattr(self.club, k)
                    if current == saved:
                        continue
                    if isinstance(current, (dict, set)):
                        current.clear()
                        current.update(saved)
                    elif isinstance(current, list):
                        current[:] = saved
                    else:
                        setattr(self.club, k, saved)
                raise

    def new_pc_id(self):
        self.club.last_pc += 1
        return self.club.last_pc

    def payments(self):
        return tuple(self.club.payments)

    def balance(self, uid):
        return self.club.balance(uid)

    def charge(self, uid, amount, at, booking_id=None):
        self.club.charge(uid, amount, at, booking_id)

    def use_receipt(self, uid, receipt):
        key = (uid, receipt)
        if key in self.club.receipts:
            return False
        self.club.receipts.add(key)
        return True
