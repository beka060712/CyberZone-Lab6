from datetime import timedelta
from .base import Service, operation
from .bookings import occupied, session_slot
from .dto import ClubView
from .errors import BusinessError, InvalidRequest, allow


class QueryService(Service):
    def view(self):
        # Шаблонам передаём снимок коллекций, без методов записи репозитория.
        return ClubView(
            {u.id: u for u in self.repo.users.all()},
            {p.id: p for p in self.repo.pcs.all()},
            {z.name: z for z in self.repo.zones.all()},
            {t.id: t for t in self.repo.tariffs.all()},
            {b.id: b for b in self.repo.bookings.all()},
            self.repo.payments(),
        )

    def hourly(self):
        return {t.zone: t.price for t in self.repo.tariffs.all() if t.minutes == 60}

    def computer(self, key):
        return self.repo.pcs.one(key)

    def search(self, query, zone, state, minimum, ceiling, order, descending):
        rates = self.hourly()
        rows = [
            p
            for p in self.repo.pcs.all()
            if (not zone or p.zone == zone)
            and query.strip().casefold() in p.name.casefold()
            and p.ram >= minimum
            and (ceiling is None or rates[p.zone] <= ceiling)
            and (not state or ("ready" if p.ready else "repair") == state)
        ]
        return sorted(
            rows,
            key=lambda p: (p.ram, p.name) if order == "ram" else p.name,
            reverse=descending,
        )

    def inventory(self, busy):
        pcs = self.repo.pcs.all()
        result = {}
        for zone in self.repo.zones.all():
            seats = [p for p in pcs if p.zone == zone.name]
            free = [p for p in seats if p.ready and p.id not in busy]
            result[zone.name] = {
                "total": len(seats),
                "free": len(free),
                "example": free[0].name if free else "",
            }
        return result

    def live(self):
        now = self.clock()
        rows = self.repo.bookings.all()
        zones = self.inventory(
            occupied(rows, now, now + timedelta(microseconds=1), now)
        )
        playing = sum(b.state == "active" for b in rows)
        working = sum(p.ready for p in self.repo.pcs.all())
        return {
            "time": now.strftime("%H:%M"),
            "zones": zones,
            "free": sum(z["free"] for z in zones.values()),
            "total": len(self.repo.pcs.all()),
            "playing": playing,
            "load": round(100 * playing / working) if working else 0,
        }

    @operation("floor.schedule", write=False)
    def schedule(self, zone, day, time, minutes):
        self.repo.zones.one(zone)
        now = self.clock()
        slot = session_slot(day, time, minutes, now)
        plan = next(
            (
                t
                for t in self.repo.tariffs.all()
                if t.zone == zone and t.minutes == minutes
            ),
            None,
        )
        if not plan:
            raise BusinessError(
                "duration", "Тізімнен сеанс ұзақтығын таңдаңыз.", "minutes"
            )
        busy = occupied(self.repo.bookings.all(), slot.start, slot.end, now)
        return plan, slot.end, busy, self.inventory(busy)

    @operation("report.read", write=False)
    def dashboard(self, actor, period, zone):
        allow(actor, "boss")
        if period not in ("day", "month") or (
            zone and zone not in {z.name for z in self.repo.zones.all()}
        ):
            raise InvalidRequest("filter", "Есеп кезеңі мен аймақты тексеріңіз.")
        now = self.clock()
        pcs = [p for p in self.repo.pcs.all() if not zone or p.zone == zone]
        ids = {p.id for p in pcs}
        records = self.repo.bookings.all()
        monthly = [
            b
            for b in records
            if b.state == "done"
            and b.pc_id in ids
            and (b.finished.year, b.finished.month) == (now.year, now.month)
        ]
        daily = [b for b in monthly if b.finished.date() == now.date()]
        active = {b.pc_id for b in records if b.state == "active"}
        loads = []
        for z in self.repo.zones.all():
            if zone and z.name != zone:
                continue
            working = {p.id for p in pcs if p.ready and p.zone == z.name}
            count = len(working & active)
            loads.append(
                (
                    z.name,
                    count,
                    len(working),
                    round(100 * count / len(working)) if working else 0,
                )
            )
        return dict(
            day=sum(b.cost for b in daily),
            month=sum(b.cost for b in monthly),
            loads=loads,
            sessions=sorted(
                daily if period == "day" else monthly,
                key=lambda b: b.finished,
                reverse=True,
            ),
        )
