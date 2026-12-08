from .base import Service, operation
from .errors import BusinessError, Forbidden, InvalidRequest, allow


class WalletService(Service):
    @operation("wallet.debit")
    def pay_booking(self, actor, booking_id):
        allow(actor, "player")
        b = self.repo.bookings.one(booking_id)
        if b.user_id != actor.id:
            raise Forbidden()
        if any(p.booking_id == booking_id for p in self.repo.payments()):
            return False
        missing = b.cost - self.repo.balance(actor.id)
        if missing > 0:
            raise BusinessError(
                "balance", f"Теңгерімде {missing} ₸ жетіспейді.", "tariff"
            )
        self.repo.charge(actor.id, -b.cost, self.clock(), b.id)
        return True

    @operation("wallet.topup")
    def top_up(self, actor, amount, receipt):
        allow(actor, "player")
        if type(amount) is not int or not 1 <= amount <= 100000:
            raise BusinessError(
                "amount", "1–100 000 аралығындағы бүтін соманы енгізіңіз.", "amount"
            )
        if len(receipt) != 32:
            raise InvalidRequest("receipt", "Төлем формасын қайта ашыңыз.")
        if not self.repo.use_receipt(actor.id, receipt):
            return False
        self.repo.charge(actor.id, amount, self.clock())
        return True

    @operation("wallet.statement", write=False)
    def statement(self, actor):
        allow(actor, "player")
        return [p for p in reversed(self.repo.payments()) if p.user_id == actor.id]
