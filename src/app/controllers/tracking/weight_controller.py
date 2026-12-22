from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ...services.errors import ConflictError, ValidationError
from ...services.weight_service import WeightService
from ..base import form_values, get_or_404, render_form, today_iso

bp = Blueprint("weight", __name__, url_prefix="/weight")


def _page(errors=None, values=None, confirm=None, status=200):
    entries, chart = WeightService.history(current_user)
    return render_template("weight/index.html", entries=entries, chart=chart,
                           errors=errors or {}, confirm=confirm,
                           values=values or {"measurement_date": today_iso()}), status


@bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    if request.method == "GET":
        return _page()
    try:
        WeightService.record(current_user, request.form)
    except ValidationError as e:
        return _page(e.errors, form_values(request.form), status=400)
    except ConflictError as e:
        return _page(values=form_values(request.form), confirm=e.message, status=409)
    flash("Weight saved.", "success")
    return redirect(url_for("weight.index"))


@bp.route("/<int:weight_id>/edit", methods=["GET", "POST"])
@login_required
def edit(weight_id):
    entry = get_or_404(WeightService.get_owned, current_user, weight_id)
    if request.method == "GET":
        values = {"measurement_date": entry.measurement_date.isoformat(),
                  "weight_kg": f"{float(entry.weight_kg):g}", "note": entry.note or ""}
        return render_template("weight/edit.html", entry=entry, errors={}, values=values)
    try:
        WeightService.update(current_user, weight_id, request.form)
    except ValidationError as e:
        return render_form("weight/edit.html", e.errors, form_values(request.form), entry=entry)
    flash("Weight entry updated.", "success")
    return redirect(url_for("weight.index"))


@bp.route("/<int:weight_id>/delete", methods=["POST"])
@login_required
def delete(weight_id):
    get_or_404(WeightService.get_owned, current_user, weight_id)
    WeightService.delete(current_user, weight_id)
    flash("Weight entry deleted.", "success")
    return redirect(url_for("weight.index"))
