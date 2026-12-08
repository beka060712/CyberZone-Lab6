from datetime import datetime
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor
import pytest
from cyberzone.business.dto import BookRequest, ComputerInput
from cyberzone.business.errors import BusinessError, Missing, Forbidden, ServiceFailure
from cyberzone.models import Computer, Tariff, Payment, Booking
from cyberzone.mock_data import seed
from cyberzone.memory import MemoryRepository
from cyberzone.services import assemble

NOW = datetime(2026, 11, 2, 17, 58)
REQ = BookRequest(19, 3, "2026-11-03", "18:00")
ITEM = ComputerInput("VIP-EX", "VIP", 32, True)


class SpyEvents:
    def __init__(self):
        self.entries = []

    def record(self, *args):
        self.entries.append(args)


@pytest.fixture
def case():
    repo = MemoryRepository(seed(NOW))
    events = SpyEvents()
    return SimpleNamespace(
        repo=repo,
        services=assemble(repo, lambda: NOW, events),
        events=events,
        player=repo.users.one(1),
        admin=repo.users.one(2),
        boss=repo.users.one(3),
    )


def test_u01_pc_model():
    with pytest.raises(ValueError):
        Computer(1, "PC", "VIP", 0)


def test_u02_tariff_model():
    with pytest.raises(ValueError):
        Tariff(1, "VIP", "Бір сағат", 0, 1500)


def test_u03_booking_model():
    with pytest.raises(ValueError):
        Booking(1, 1, 1, 1, NOW, NOW, 1500)


def test_u04_payment_model():
    with pytest.raises(ValueError):
        Payment(1, 1, 500, NOW, 4)


def test_u05_overlap(case):
    s = case.services.bookings
    s.create(case.player, REQ)
    with pytest.raises(BusinessError, match="бос емес"):
        s.create(case.repo.users.one(4), REQ)
    assert len(case.repo.bookings.all()) == 5


def test_u06_insufficient(case):
    case.repo.charge(1, -9500, NOW)
    before = case.repo.payments()
    with pytest.raises(BusinessError, match="жетіспейді"):
        case.services.bookings.create(case.player, REQ)
    assert case.repo.payments() == before


def test_u07_past(case):
    with pytest.raises(BusinessError, match="Келешектегі"):
        case.services.bookings.create(
            case.player, BookRequest(19, 3, "2026-11-01", "18:00")
        )


def test_u08_wrong_zone(case):
    with pytest.raises(BusinessError, match="Осы аймақтың тарифін"):
        case.services.bookings.create(
            case.player, BookRequest(19, 1, "2026-11-03", "18:00")
        )


def test_u09_privacy(case):
    with pytest.raises(Forbidden):
        case.services.bookings.detail(case.player, 2)


def test_u10_create_and_charge(case):
    old = case.repo.balance(1)
    b = case.services.bookings.create(case.player, REQ)
    assert b.cost == 1500 and case.repo.balance(1) == old - 1500
    assert case.repo.payments()[-1].booking_id == b.id


def test_u11_topup_repeat(case):
    s = case.services.wallet
    assert s.top_up(case.player, 500, "a" * 32)
    assert not s.top_up(case.player, 500, "a" * 32)
    assert case.repo.balance(1) == 10100


def test_u12_finish(case):
    b = case.services.bookings.change_state(case.admin, 3, "finish")
    assert b.state == "done" and b.finished == NOW


def test_u13_edit_price(case):
    old = case.repo.bookings.one(4).cost
    case.services.stock.price(case.admin, 3, 1800)
    assert (
        case.repo.tariffs.one(3).price == 1800 and case.repo.bookings.one(4).cost == old
    )


def test_u14_new_pc(case):
    pc = case.services.stock.save(case.admin, None, ITEM)
    assert case.repo.pcs.one(pc.id) == pc and pc.id == 31


def test_u15_adjacent(case):
    s = case.services.bookings
    s.create(case.player, REQ)
    b = s.create(case.player, BookRequest(19, 3, "2026-11-03", "19:00"))
    assert b.start.hour == 19


def test_u16_first_instant(case):
    with pytest.raises(BusinessError):
        case.services.query.schedule("VIP", "2026-11-02", "17:58", 60)
    assert case.services.query.schedule("VIP", "2026-11-02", "17:59", 60)[1].hour == 18


def test_u17_midnight(case):
    slot = case.services.query.schedule("VIP", "2026-11-02", "23:30", 60)
    assert slot[1] == datetime(2026, 11, 3, 0, 30)


def test_u18_missing_record(case):
    with pytest.raises(Missing):
        case.repo.pcs.remove(9000)


def test_u19_duplicate_id(case):
    with pytest.raises(BusinessError):
        case.repo.pcs.add(1, case.repo.pcs.one(2))
    assert case.repo.pcs.one(1).name == "Standard-01"


def test_u20_storage_failure(case, monkeypatch):
    before = case.repo.payments()

    def fail(uid, amount, at, booking_id=None):
        case.repo.club.charge(uid, amount, at, booking_id)
        raise OSError("private test value")

    monkeypatch.setattr(case.repo, "charge", fail)
    with pytest.raises(ServiceFailure) as exc:
        case.services.bookings.create(case.player, REQ)
    assert "private" not in str(exc.value)
    assert len(case.repo.bookings.all()) == 4 and case.repo.payments() == before
    assert case.events.entries[-1][0] == "ERROR"


def test_u21_competing_players(case):
    def reserve(user):
        try:
            return case.services.bookings.create(user, REQ).id
        except BusinessError as exc:
            return exc.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        result = list(pool.map(reserve, (case.player, case.repo.users.one(4))))
    assert set(result) == {5, "overlap"} and len(case.repo.payments()) == 7


def test_u22_state_order(case):
    with pytest.raises(BusinessError, match="сәйкес келмейді"):
        case.services.bookings.change_state(case.admin, 4, "finish")
    assert case.repo.bookings.one(4).state == "waiting"


def test_u23_zero_capacity(case):
    for pc in case.repo.pcs.all():
        pc.ready = False
    report = case.services.query.dashboard(case.boss, "day", "VIP")
    assert report["loads"] == [("VIP", 0, 0, 0)]


def test_u24_registration_duplicate(case):
    with pytest.raises(BusinessError) as exc:
        case.services.accounts.register(
            "Жаңа", "PLAYER@CLUB.TEST", "DemoPass88", "DemoPass88"
        )
    assert "email" in exc.value.fields and len(case.repo.users.all()) == 4
