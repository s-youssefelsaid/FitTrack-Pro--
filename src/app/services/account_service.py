from .. import config as c
from ..models import User
from ..repositories.account_repository import AccountRepository
from .errors import ValidationError
from .validator import InputValidator


class AccountService:
    @staticmethod
    def delete_account(user: User, form) -> None:
        v = InputValidator()
        if not user.verify_password(form.get("password") or ""):
            v.fail("password", "Password is incorrect.")
        if (form.get("confirm") or "").strip() != c.DELETE_CONFIRM_WORD:
            v.fail("confirm", f"Type {c.DELETE_CONFIRM_WORD} to confirm.")
        if not v.ok:
            raise ValidationError(v.errors)
        AccountRepository.delete_everything(user.user_id)
