from dataclasses import dataclass
from .business.accounts import AccountService
from .business.bookings import BookingService
from .business.ports import (
    AccountActions,
    BookingActions,
    StockActions,
    WalletActions,
    QueryActions,
)
from .business.query import QueryService
from .business.stock import StockService
from .business.wallet import WalletService


@dataclass(frozen=True)
class Services:
    accounts: AccountActions
    bookings: BookingActions
    stock: StockActions
    wallet: WalletActions
    query: QueryActions


def assemble(repo, clock, events):
    wallet = WalletService(repo, clock, events)
    return Services(
        AccountService(repo, clock, events),
        BookingService(repo, clock, events, wallet),
        StockService(repo, clock, events),
        wallet,
        QueryService(repo, clock, events),
    )
