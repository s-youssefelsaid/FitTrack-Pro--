from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ...services.errors import ValidationError
from ...services.profile_service import ProfileService
from ..base import form_values, render_form

bp = Blueprint("profile", __name__, url_prefix="/profile")


def _user_values():
    u = current_user
    return {"full_name": u.full_name, "email": u.email,
            "height_cm": "" if u.height_cm is None else f"{float(u.height_cm):g}",
            "preferred_routine_category": u.preferred_routine_category or ""}


@bp.route("/", methods=["GET"])
@login_required
def view():
    return render_template("profile/profile.html", errors={}, values=_user_values(), pw_errors={})


@bp.route("/", methods=["POST"])
@login_required
def update():
    try:
        ProfileService.update_profile(current_user, request.form)
    except ValidationError as e:
        return render_form("profile/profile.html", e.errors, form_values(request.form),
                           pw_errors={})
    flash("Profile saved.", "success")
    return redirect(url_for("profile.view"))


@bp.route("/password", methods=["POST"])
@login_required
def change_password():
    try:
        ProfileService.change_password(current_user, request.form)
    except ValidationError as e:
        return render_template("profile/profile.html", errors={}, values=_user_values(),
                               pw_errors=e.errors), 400
    flash("Password changed.", "success")
    return redirect(url_for("profile.view"))
