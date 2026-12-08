from datetime import datetime, timedelta
from ..models import Booking
from .base import Service, operation
from .dto import Slot
from .ports import Billing
from .errors import BusinessError, Missing, Forbidden, allow


def session_slot(day, time, minutes, now):
    try:
        start = datetime.strptime(day + " " + time, "%Y-%m-%d %H:%M")
    except ValueError:
        raise BusinessError(
            "date_format", "Күн мен басталу уақытын толық енгізіңіз.", "date"
        ) from None
    if start <= now or start.year > 9998:
        raise BusinessError("past", "Келешектегі күн мен уақытты таңдаңыз.", "date")
    if minutes is None or not 1 <= minutes <= 1440:
        raise BusinessError("duration", "Тізімнен сеанс ұзақтығын таңдаңыз.", "minutes")
    return Slot(start, start + timedelta(minutes=minutes))


def occupied(bookings, start, end, now):
    # Смежные сеансы допускаются: конец интервала не входит в бронь.
    return {b.pc_id for b in bookings if b.blocks(start, end, now)}


class BookingService(Service):
    def __init__(self, repo, clock, events, billing: Billing):
        super().__init__(repo, clock, events)
        self.billing = billing

    @operation("booking.create")
    def create(self, actor, request):
        allow(actor, "player")
        try:
            pc = self.repo.pcs.one(request.pc_id)
        except Missing:
            pc = None
        if not pc or not pc.ready:
            raise BusinessError(
                "hardware", "Жұмыс істейтін компьютерді таңдаңыз.", "pc"
            )
        try:
            tariff = self.repo.tariffs.one(request.tariff_id)
        except Missing:
            tariff = None
        if not tariff or tariff.zone != pc.zone:
            raise BusinessError(
                "tariff_zone", "Осы аймақтың тарифін таңдаңыз.", "tariff"
            )
        now = self.clock()
        slot = session_slot(request.date, request.time, tariff.minutes, now)
        rows = self.repo.bookings.all()
        if pc.id in occupied(rows, slot.start, slot.end, now):
            raise BusinessError(
                "overlap", "Бұл уақытта орын бос емес. Басқа уақытты таңдаңыз.", "time"
            )
        bid = max((b.id for b in rows), default=0) + 1
        booking = Booking(
            bid, actor.id, pc.id, tariff.id, slot.start, slot.end, tariff.price
        )
        self.repo.bookings.add(bid, booking)
        self.billing.pay_booking(actor, bid)
        return booking

    @operation("session.transition")
    def change_state(self, actor, booking_id, action):
        allow(actor, "admin")
        b = self.repo.bookings.one(booking_id)
        now = self.clock()
        if action == "confirm" and b.state == "waiting" and now < b.end:
            b.state = "confirmed"
        elif action == "start" and b.state == "confirmed" and b.start <= now < b.end:
            if any(
                other.pc_id == b.pc_id and other.state == "active"
                for other in self.repo.bookings.all()
            ):
                raise BusinessError("unfinished", "Алдыңғы сеансты алдымен аяқтаңыз.")
            b.state, b.started = "active", now
        elif action == "finish" and b.state == "active":
            b.state, b.finished = "done", now
        else:
            raise BusinessError(
                "transition",
                "Әрекет бронь күйіне немесе сеанс уақытына сәйкес келмейді.",
            )
        self.repo.bookings.update(b.id, b)
        return b

    @operation("booking.detail", write=False)
    def detail(self, actor, booking_id):
        allow(actor, "player", "admin")
        b = self.repo.bookings.one(booking_id)
        if actor.role == "player" and b.user_id != actor.id:
            raise Forbidden()
        return b

    @operation("booking.history", write=False)
    def history(self, actor, day=""):
        allow(actor, "player", "admin")
        return sorted(
            (
                b
                for b in self.repo.bookings.all()
                if (actor.role == "admin" or b.user_id == actor.id)
                and (not day or b.start.date().isoformat() == day)
            ),
            key=lambda b: b.start,
            reverse=True,
        )
