from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError

from .. import config as c
from ..models import User
from ..repositories.user_repository import UserRepository
from .errors import AuthError, ServiceError, ValidationError
from .validator import InputValidator

GENERIC_LOGIN_ERROR = "Incorrect email or password."


class AuthService:
    @staticmethod
    def register(form: dict) -> User:
        v = InputValidator()
        name = v.text("full_name", form.get("full_name"), min_len=c.NAME_MIN, max_len=c.NAME_MAX,
                      label="Full name")
        email = v.email("email", form.get("email"))
        password = v.password("password", form.get("password"), form.get("confirm_password"),
                              min_len=c.PASSWORD_MIN)
        height = v.number("height_cm", form.get("height_cm"), lo=c.HEIGHT_MIN, hi=c.HEIGHT_MAX,
                          required=False, decimals=1, label="Height (cm)")
        if email and "email" not in v.errors and UserRepository.email_taken(email):
            v.fail("email", "This email is already registered.")
        if not v.ok:
            raise ValidationError(v.errors)

        user = User(full_name=name, email=email, height_cm=height)
        user.set_password(password)
        try:
            return UserRepository.add(user)
        except IntegrityError:
            UserRepository.rollback()
            raise ValidationError({"email": "This email is already registered."})
        except Exception as exc:
            UserRepository.rollback()
            raise ServiceError("Your account could not be created. Please try again.") from exc

    @staticmethod
    def authenticate(email: str, password: str, now: datetime | None = None) -> User:
        now = now or datetime.now(UTC).replace(tzinfo=None)
        v = InputValidator()
        v.text("email", email, label="Email")
        v.text("password", password, label="Password")
        if not v.ok:
            raise ValidationError(v.errors)

        user = UserRepository.find_by_email(email)
        if user is None:
            raise AuthError(GENERIC_LOGIN_ERROR)
        if user.is_locked(now):
            raise AuthError("Too many failed attempts. This account is locked for 15 minutes.")
        if not user.verify_password(password):
            user.record_failed_login(now)
            UserRepository.save()
            if user.is_locked(now):
                raise AuthError("Too many failed attempts. This account is locked for 15 minutes.")
            raise AuthError(GENERIC_LOGIN_ERROR)
        user.reset_failed_logins()
        UserRepository.save()
        return user
