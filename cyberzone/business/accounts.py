import re
from werkzeug.security import check_password_hash, generate_password_hash
from ..models import User
from .base import Service, operation
from .errors import BusinessError, Missing, allow


class AccountService(Service):
    @operation("user.register")
    def register(self, name, email, password, confirm):
        name, email = name.strip(), email.strip().lower()
        errors = {}
        if not 2 <= len(name) <= 60:
            errors["name"] = "Атыңыз 2–60 таңбадан тұруы керек."
        if len(email) > 254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
            errors["email"] = "Поштаны name@example.kz үлгісімен енгізіңіз."
        elif any(u.email == email for u in self.repo.users.all()):
            errors["email"] = "Бұл пошта тіркелген."
        if not 8 <= len(password) <= 128 or not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
            errors["password"] = "Құпиясөз 8–128 таңбадан тұрып, әріп пен сан қамтуы керек."  # nosec B105: validation message, not a credential
        if password != confirm:
            errors["confirm"] = "Құпиясөздер сәйкес келмейді."
        if errors:
            raise BusinessError(
                "registration", "Тіркелу өрістерін тексеріңіз.", fields=errors
            )
        uid = max((u.id for u in self.repo.users.all()), default=0) + 1
        user = User(uid, name, email, generate_password_hash(password))
        self.repo.users.add(uid, user)
        return user

    @operation("user.login", write=False)
    def authenticate(self, email, password):
        u = next(
            (u for u in self.repo.users.all() if u.email == email.strip().lower()), None
        )
        if not u or not check_password_hash(u.password_hash, password):
            raise BusinessError(
                "credentials", "Пошта мен құпиясөзді тексеріңіз.", "email"
            )
        return u

    @operation("user.preference")
    def preference(self, actor, zone):
        allow(actor, "player")
        if zone and zone not in {z.name for z in self.repo.zones.all()}:
            raise BusinessError("zone", "Тізімнен аймақты таңдаңыз.", "zone")
        actor.zone = zone
        self.repo.users.update(actor.id, actor)

    @operation("user.rename")
    def rename(self, actor, uid, name):
        allow(actor, "admin")
        user = self.repo.users.one(uid)
        if user.role != "player":
            raise Missing()
        name = name.strip()
        if not 2 <= len(name) <= 60:
            raise BusinessError("name", "Аты 2–60 таңбадан тұруы керек.", "name")
        user.name = name
        self.repo.users.update(uid, user)
        return user
