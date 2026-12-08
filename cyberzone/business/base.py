from functools import wraps
from uuid import uuid4
from .errors import BusinessError, ServiceFailure
from .ports import Repository, Events


class Service:
    def __init__(self, repo: Repository, clock, events: Events):
        self.repo = repo
        self.clock = clock
        self.events = events


def operation(name, *, write=True):
    def decorate(method):
        @wraps(method)
        def execute(self, *args, **kwargs):
            reference = uuid4().hex[:12]
            self.events.record("INFO", name, "begin", reference)
            try:
                with self.repo.atomic() if write else self.repo.read():
                    result = method(self, *args, **kwargs)
            except ServiceFailure as exc:
                self.events.record("ERROR", name, "failed", reference, exc.code)
                raise
            except BusinessError as exc:
                self.events.record("WARNING", name, "rejected", reference, exc.code)
                raise
            except Exception as exc:
                # В журнал не попадают запросы, пароли и содержимое исключений хранилища.
                self.events.record(
                    "ERROR", name, "failed", reference, type(exc).__name__
                )
                raise ServiceFailure() from exc
            self.events.record("INFO", name, "done", reference)
            return result

        return execute

    return decorate
