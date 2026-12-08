from ..models import Computer
from .base import Service, operation
from .errors import BusinessError, allow


class StockService(Service):
    @operation("stock.save")
    def save(self, actor, pc_id, item):
        allow(actor, "admin")
        pc = self.repo.pcs.one(pc_id) if pc_id is not None else None
        errors = {}
        name = item.name.strip()
        if not 2 <= len(name) <= 40:
            errors["name"] = "Атау 2–40 таңбадан тұруы керек."
        elif any(
            other.id != pc_id and other.name.casefold() == name.casefold()
            for other in self.repo.pcs.all()
        ):
            errors["name"] = "Бұл атау басқа компьютерге берілген."
        if item.zone not in {z.name for z in self.repo.zones.all()}:
            errors["zone"] = "Аймақты тізімнен таңдаңыз."
        if type(item.ram) is not int or not 4 <= item.ram <= 256:
            errors["ram"] = "Жад көлемін 4–256 ГБ аралығында енгізіңіз."
        if len(item.note) > 240:
            errors["note"] = "Ескертпе 240 таңбадан аспауы керек."
        history = [b for b in self.repo.bookings.all() if b.pc_id == pc_id]
        if pc and pc.zone != item.zone and history:
            errors["zone"] = "Бронь тарихы бар компьютердің аймағын өзгертуге болмайды."
        if not item.ready and any(
            b.state == "active" or (b.state != "done" and b.end > self.clock())
            for b in history
        ):
            errors["ready"] = "Броньдалған компьютерді жөндеуге жіберуге болмайды."
        if errors:
            raise BusinessError(
                "equipment", "Жабдық деректерін тексеріңіз.", fields=errors
            )
        key = pc_id if pc else self.repo.new_pc_id()
        result = Computer(key, name, item.zone, item.ram, item.ready, item.note)
        if pc:
            self.repo.pcs.update(key, result)
        else:
            self.repo.pcs.add(key, result)
        return result

    @operation("stock.delete")
    def delete(self, actor, pc_id):
        allow(actor, "admin")
        self.repo.pcs.one(pc_id)
        if any(b.pc_id == pc_id for b in self.repo.bookings.all()):
            raise BusinessError(
                "has_history", "Бронь тарихы бар компьютерді жоюға болмайды."
            )
        self.repo.pcs.remove(pc_id)

    @operation("tariff.price")
    def price(self, actor, tariff_id, amount):
        allow(actor, "admin")
        tariff = self.repo.tariffs.one(tariff_id)
        if type(amount) is not int or not 1 <= amount <= 100000:
            raise BusinessError(
                "price", "1–100 000 ₸ аралығындағы бағаны енгізіңіз.", "price"
            )
        tariff.price = amount
        self.repo.tariffs.update(tariff.id, tariff)
        return tariff
