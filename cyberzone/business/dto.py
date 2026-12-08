from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class BookRequest:
    pc_id: int | None
    tariff_id: int | None
    date: str
    time: str


@dataclass(frozen=True)
class ComputerInput:
    name: str
    zone: str
    ram: int | None
    ready: bool
    note: str = ""


@dataclass(frozen=True)
class Slot:
    start: datetime
    end: datetime

    def __post_init__(self):
        if self.end <= self.start:
            raise ValueError("Сеанстың аяқталуы басталуынан кейін болуы керек.")


@dataclass(frozen=True)
class ClubView:
    users: dict
    pcs: dict
    zones: dict
    tariffs: dict
    bookings: dict
    payments: tuple

    def balance(self, uid):
        return sum(p.amount for p in self.payments if p.user_id == uid)
