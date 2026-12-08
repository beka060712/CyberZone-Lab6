from dataclasses import dataclass, field
from datetime import timedelta
from threading import RLock

from werkzeug.security import generate_password_hash
from .models import Booking, Computer, Payment, Tariff, User, Zone, local_now


@dataclass
class Club:
    users: dict
    zones: dict
    pcs: dict
    tariffs: dict
    bookings: dict
    payments: list
    last_pc: int
    lock: RLock = field(default_factory=RLock)
    receipts: set = field(default_factory=set)

    def balance(self, user_id):
        return sum(p.amount for p in self.payments if p.user_id == user_id)

    def charge(self, user_id, amount, at, booking_id=None):
        self.payments.append(
            Payment(len(self.payments) + 1, user_id, amount, at, booking_id)
        )


def seed(now=None):
    now = now or local_now()
    zones = {
        z.name: z
        for z in [
            Zone("Standard", "Күнделікті ойынға"),
            Zone("VIP", "Жоғары өнімділік"),
            Zone("Bootcamp", "Командалық жаттығуға"),
        ]
    }
    password = generate_password_hash("CyberZone5!")
    users = {
        i: User(i, name, email + "@club.test", password, role)
        for i, (name, email, role) in enumerate(
            [
                ("Айдана", "player", "player"),
                ("Мирас", "admin", "admin"),
                ("Дана", "boss", "boss"),
                ("Арман", "arman", "player"),
            ],
            1,
        )
    }
    pcs = {}
    for zone, count, ram in [("Standard", 16, 16), ("VIP", 8, 32), ("Bootcamp", 6, 64)]:
        for n in range(1, count + 1):
            i = len(pcs) + 1
            pcs[i] = Computer(
                i,
                f"{zone}-{n:02}",
                zone,
                ram,
                n != count,
                "Құлаққап пен микрофон бар" if n % 3 == 0 else "",
            )
    tariffs = {}
    for zone, hourly in [("Standard", 900), ("VIP", 1500), ("Bootcamp", 1800)]:
        for minutes, price in [(60, hourly), (180, hourly * 2 + hourly // 2)]:
            i = len(tariffs) + 1
            tariffs[i] = Tariff(
                i,
                zone,
                "Бір сағат" if minutes == 60 else "Үш сағаттық пакет",
                minutes,
                price,
            )
    club = Club(users, zones, pcs, tariffs, {}, [], len(pcs))
    for uid in [1, 4]:
        club.charge(uid, 12000, now - timedelta(days=3))
    for i, (uid, pc, tariff, when, state) in enumerate(
        [
            (1, 1, 1, now - timedelta(days=1, hours=2), "done"),
            (4, 18, 3, now - timedelta(hours=2), "done"),
            (4, 2, 1, now - timedelta(minutes=10), "active"),
            (1, 17, 3, now + timedelta(days=1), "waiting"),
        ],
        1,
    ):
        end = when + timedelta(hours=1)
        club.bookings[i] = Booking(
            i,
            uid,
            pc,
            tariff,
            when,
            end,
            tariffs[tariff].price,
            state,
            when if state in ("active", "done") else None,
            end if state == "done" else None,
        )
        club.charge(
            uid,
            -tariffs[tariff].price,
            when - timedelta(minutes=15) if when < now else now,
            i,
        )
    return club
