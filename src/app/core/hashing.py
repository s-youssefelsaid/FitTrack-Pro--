import os
from abc import ABC, abstractmethod

import bcrypt
from werkzeug.security import check_password_hash, generate_password_hash


class PasswordHasher(ABC):
    name = ""

    @abstractmethod
    def hash(self, raw: str) -> str:
        ...

    @abstractmethod
    def verify(self, raw: str, hashed: str) -> bool:
        ...

    @abstractmethod
    def owns(self, hashed: str) -> bool:
        ...


class BcryptAdapter(PasswordHasher):
    name = "bcrypt"

    def hash(self, raw: str) -> str:
        return bcrypt.hashpw(raw.encode("utf-8"), bcrypt.gensalt()).decode("ascii")

    def verify(self, raw: str, hashed: str) -> bool:
        try:
            return bcrypt.checkpw(raw.encode("utf-8"), hashed.encode("ascii"))
        except ValueError:
            return False

    def owns(self, hashed: str) -> bool:
        return hashed.startswith(("$2a$", "$2b$", "$2y$"))


class WerkzeugPbkdf2Adapter(PasswordHasher):
    name = "pbkdf2"

    def hash(self, raw: str) -> str:
        return generate_password_hash(raw, method="pbkdf2:sha256:600000")

    def verify(self, raw: str, hashed: str) -> bool:
        try:
            return check_password_hash(hashed, raw)
        except ValueError:
            return False

    def owns(self, hashed: str) -> bool:
        return hashed.startswith("pbkdf2:")


HASHERS = {h.name: h for h in (BcryptAdapter(), WerkzeugPbkdf2Adapter())}


def current_hasher() -> PasswordHasher:
    return HASHERS[os.environ.get("FITTRACK_PASSWORD_HASHER", "bcrypt")]


def verify_any(raw: str, hashed: str) -> bool:
    for hasher in HASHERS.values():
        if hasher.owns(hashed):
            return hasher.verify(raw, hashed)
    return False
