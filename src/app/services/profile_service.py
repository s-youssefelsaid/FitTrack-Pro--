from .. import config as c
from ..models import User
from ..repositories.user_repository import UserRepository
from .errors import ValidationError
from .validator import InputValidator


class ProfileService:
    @staticmethod
    def update_profile(user: User, form: dict) -> User:
        v = InputValidator()
        name = v.text("full_name", form.get("full_name"), min_len=c.NAME_MIN, max_len=c.NAME_MAX,
                      label="Full name")
        email = v.email("email", form.get("email"))
        height = v.number("height_cm", form.get("height_cm"), lo=c.HEIGHT_MIN, hi=c.HEIGHT_MAX,
                          required=False, decimals=1, label="Height (cm)")
        category = v.choice("preferred_routine_category", form.get("preferred_routine_category"),
                            c.ROUTINE_CATEGORIES, required=False, label="Preferred category")

        email_changed = email is not None and email != user.email
        if email_changed:
            if UserRepository.email_taken(email, exclude_user_id=user.user_id):
                v.fail("email", "This email is already used by another account.")
            elif not user.verify_password(form.get("current_password") or ""):
                v.fail("current_password", "Enter your current password to change the email.")
        if not v.ok:
            raise ValidationError(v.errors)

        user.full_name = name
        user.email = email
        user.height_cm = height
        user.preferred_routine_category = category
        UserRepository.save()
        return user

    @staticmethod
    def change_password(user: User, form: dict) -> None:
        v = InputValidator()
        if not user.verify_password(form.get("current_password") or ""):
            v.fail("current_password", "Current password is incorrect.")
        v.password("new_password", form.get("new_password"), form.get("confirm_new_password"),
                   min_len=c.PASSWORD_MIN, confirm_field="confirm_new_password")
        if not v.ok:
            raise ValidationError(v.errors)
        user.set_password(form["new_password"])
        UserRepository.save()
