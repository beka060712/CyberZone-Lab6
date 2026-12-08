class BusinessError(Exception):
    status = 422

    def __init__(self, code, message, field=None, *, fields=None):
        super().__init__(message)
        self.code = code
        self.fields = dict(fields or {})
        if field:
            self.fields[field] = message


class Missing(BusinessError):
    status = 404

    def __init__(self):
        super().__init__("not_found", "Жазба табылмады.")


class Forbidden(BusinessError):
    status = 403

    def __init__(self):
        super().__init__("forbidden", "Бұл әрекетке рұқсатыңыз жоқ.")


class InvalidRequest(BusinessError):
    status = 400


class ServiceFailure(BusinessError):
    status = 503

    def __init__(self):
        super().__init__(
            "unavailable", "Қызмет уақытша қолжетімсіз. Кейін қайталап көріңіз."
        )


def allow(actor, *roles):
    if actor is None or actor.role not in roles:
        raise Forbidden()
