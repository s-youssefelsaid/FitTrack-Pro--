import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class InputValidator:
    def __init__(self):
        self.errors: dict = {}

    @property
    def ok(self) -> bool:
        return not self.errors

    def fail(self, field, message):
        self.errors.setdefault(field, message)
        return None

    def text(self, field, value, *, required=True, min_len=0, max_len=None, label=None):
        label = label or field.replace("_", " ").capitalize()
        value = (value or "").strip()
        if not value:
            return self.fail(field, f"{label} is required.") if required else None
        if len(value) < min_len:
            return self.fail(field, f"{label} must be at least {min_len} characters.")
        if max_len and len(value) > max_len:
            return self.fail(field, f"{label} must be at most {max_len} characters.")
        return value

    def email(self, field, value):
        value = (value or "").strip().lower()
        if not value:
            return self.fail(field, "Email is required.")
        if len(value) > 254 or not EMAIL_RE.match(value):
            return self.fail(field, "Enter a valid email address.")
        return value

    def password(self, field, value, confirm=None, *, min_len=8, confirm_field="confirm_password"):
        value = value or ""
        if not value:
            return self.fail(field, "Password is required.")
        if len(value) < min_len or not re.search(r"[A-Za-z]", value) or not re.search(r"\d", value):
            return self.fail(field, f"Password needs at least {min_len} characters, "
                                    "including a letter and a digit.")
        if confirm is not None and value != confirm:
            return self.fail(confirm_field, "Passwords do not match.")
        return value

    def choice(self, field, value, options, *, required=True, label=None):
        label = label or field.replace("_", " ").capitalize()
        value = (value or "").strip()
        if not value:
            return self.fail(field, f"{label} is required.") if required else None
        if value not in options:
            return self.fail(field, f"Choose a valid {label.lower()}.")
        return value

    def number(self, field, value, *, lo, hi, required=True, decimals=2, integer=False, label=None):
        label = label or field.replace("_", " ").capitalize()
        raw = (str(value).strip() if value is not None else "")
        if raw == "":
            return self.fail(field, f"{label} is required.") if required else None
        try:
            num = Decimal(raw)
        except InvalidOperation:
            return self.fail(field, f"{label} must be a number.")
        if not num.is_finite():
            return self.fail(field, f"{label} must be a number.")
        if integer and num != num.to_integral_value():
            return self.fail(field, f"{label} must be a whole number.")
        if not integer and -num.as_tuple().exponent > decimals:
            return self.fail(field, f"{label} allows at most {decimals} decimal place(s).")
        if num < Decimal(str(lo)) or num > Decimal(str(hi)):
            return self.fail(field, f"{label} must be between {lo:g} and {hi:g}.")
        return int(num) if integer else float(num)

    def date_value(self, field, value, *, required=True, allow_future=False, label=None):
        label = label or field.replace("_", " ").capitalize()
        raw = (value or "").strip() if isinstance(value, str) else value
        if not raw:
            return self.fail(field, f"{label} is required.") if required else None
        if isinstance(raw, date):
            d = raw
        else:
            try:
                d = datetime.strptime(raw, "%Y-%m-%d").date()
            except ValueError:
                return self.fail(field, f"{label} must be a valid date (YYYY-MM-DD).")
        if not allow_future and d > date.today():
            return self.fail(field, f"{label} cannot be in the future.")
        return d

    def date_range(self, start, end, field="end_date"):
        if start and end and start > end:
            self.fail(field, "Start date must not be after end date.")
