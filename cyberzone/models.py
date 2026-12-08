from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

CLUB_TIME = timezone(timedelta(hours=5))
ROLES = {"player": "Ойыншы", "admin": "Әкімші", "boss": "Басшы"}
STATES = {
    "waiting": "Растауды күтуде",
    "confirmed": "Расталды",
    "active": "Сеанс жүріп жатыр",
    "done": "Аяқталды",
}


def local_now():
    # Все часы в интерфейсе показывают местное время клуба (UTC+5).
    return datetime.now(CLUB_TIME).replace(tzinfo=None, microsecond=0)


@dataclass
class User:
    id: int
    name: str
    email: str
    password_hash: str
    role: str = "player"
    zone: str = ""

    def __post_init__(self):
        if self.id < 1 or self.role not in ROLES or not self.name.strip():
            raise ValueError("Пайдаланушы нөмірі, аты немесе рөлі жарамсыз.")


@dataclass(frozen=True)
class Zone:
    name: str
    description: str

    def __post_init__(self):
        if not self.name.strip():
            raise ValueError("Аймақ атауы бос болмауы керек.")


@dataclass
class Computer:
    id: int
    name: str
    zone: str
    ram: int
    ready: bool = True
    note: str = ""

    def __post_init__(self):
        if not 4 <= self.ram <= 256:
            raise ValueError("Жад көлемі 4–256 ГБ болуы керек.")


@dataclass
class Tariff:
    id: int
    zone: str
    title: str
    minutes: int
    price: int

    def __post_init__(self):
        if self.minutes <= 0 or self.price <= 0:
            raise ValueError("Тариф ұзақтығы мен бағасы оң болуы керек.")


@dataclass
class Booking:
    id: int
    user_id: int
    pc_id: int
    tariff_id: int
    start: datetime
    end: datetime
    cost: int
    state: str = "waiting"
    started: datetime | None = None
    finished: datetime | None = None

    def __post_init__(self):
        if self.end <= self.start or self.state not in STATES or self.cost <= 0:
            raise ValueError("Бронь аралығы, күйі немесе құны жарамсыз.")

    def blocks(self, start, end, now):
        return self.state != "done" and (
            (start < self.end and self.start < end)
            or (self.state == "active" and self.end <= now)
        )


@dataclass(frozen=True)
class Payment:
    id: int
    user_id: int
    amount: int
    at: datetime
    booking_id: int | None = None

    def __post_init__(self):
        if self.amount == 0 or (self.booking_id is not None and self.amount >= 0):
            raise ValueError("Төлем сомасы жарамсыз.")
