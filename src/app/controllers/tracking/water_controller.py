from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ...services.errors import ValidationError
from ...services.validator import InputValidator
from ...services.water_service import WaterService
from ..base import get_or_404, today_iso

bp = Blueprint("water", __name__, url_prefix="/water")


def _page(errors=None, values=None, status=200):
    v = InputValidator()
    day = v.date_value("day", request.args.get("day"), required=False) or None
    summary = WaterService.day(current_user, day)
    return render_template("water/index.html", summary=summary, errors=errors or {},
                           values=values or {"entry_date": summary["day"].isoformat()},
                           today=today_iso()), status


@bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    if request.method == "GET":
        return _page()
    try:
        entry = WaterService.add(current_user, request.form)
    except ValidationError as e:
        return _page(e.errors, {"entry_date": request.form.get("entry_date", ""),
                                "amount_ml": request.form.get("amount_ml", "")}, 400)
    flash(f"Added {entry.amount_ml} ml.", "success")
    return redirect(url_for("water.index", day=entry.entry_date.isoformat()))


@bp.route("/target", methods=["POST"])
@login_required
def target():
    try:
        WaterService.set_target(current_user, request.form)
        flash("Daily water target saved.", "success")
    except ValidationError as e:
        flash(e.errors.get("water_target_ml", e.message), "error")
    return redirect(url_for("water.index"))


@bp.route("/<int:water_id>/delete", methods=["POST"])
@login_required
def delete(water_id):
    get_or_404(WaterService.delete, current_user, water_id)
    flash("Water entry deleted.", "success")
    return redirect(url_for("water.index", day=request.form.get("day") or None))
