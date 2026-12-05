from datetime import date

from flask import abort, flash, render_template

from ..services.errors import NotFoundError


def render_form(template: str, errors: dict | None = None, values: dict | None = None, **ctx):
    values = dict(values or {})
    for secret in ("password", "confirm_password", "current_password",
                   "new_password", "confirm_new_password"):
        values.pop(secret, None)
    status = 400 if errors else 200
    return render_template(template, errors=errors or {}, values=values, **ctx), status


def form_values(form) -> dict:
    return {k: form.get(k) for k in form.keys()}


def get_or_404(fn, *args):
    try:
        return fn(*args)
    except NotFoundError:
        abort(404)


def flash_errors(message: str):
    flash(message, "error")


def today_iso() -> str:
    return date.today().isoformat()
