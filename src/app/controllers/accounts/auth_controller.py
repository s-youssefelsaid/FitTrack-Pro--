from urllib.parse import urlparse

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user

from ...services.auth_service import AuthService
from ...services.errors import AuthError, ServiceError, ValidationError
from ..base import form_values, render_form

bp = Blueprint("auth", __name__)


def _safe_next(target):
    if target and urlparse(target).netloc == "" and target.startswith("/"):
        return target
    return None


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    if request.method == "GET":
        return render_template("auth/register.html", errors={}, values={})
    try:
        AuthService.register(request.form)
    except ValidationError as e:
        return render_form("auth/register.html", e.errors, form_values(request.form))
    except ServiceError as e:
        flash(e.message, "error")
        return render_form("auth/register.html", {}, form_values(request.form))
    flash("Account created. You can now log in.", "success")
    return redirect(url_for("auth.login"))


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    if request.method == "GET":
        return render_template("auth/login.html", errors={}, values={},
                               next=request.args.get("next", ""))
    email, password = request.form.get("email", ""), request.form.get("password", "")
    nxt = _safe_next(request.form.get("next"))
    try:
        user = AuthService.authenticate(email, password)
    except ValidationError as e:
        return render_form("auth/login.html", e.errors, {"email": email}, next=nxt or "")
    except AuthError as e:
        flash(e.message, "error")
        return render_form("auth/login.html", {"_form": e.message}, {"email": email},
                           next=nxt or "")
    session.clear()
    login_user(user)
    return redirect(nxt or url_for("dashboard.index"))


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))
