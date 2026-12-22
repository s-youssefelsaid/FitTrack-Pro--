from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ...services.errors import ValidationError
from ...services.nutrition_service import NutritionService
from ...services.validator import InputValidator
from ..base import form_values, get_or_404, today_iso

bp = Blueprint("meals", __name__, url_prefix="/nutrition")


def _day_from_args():
    v = InputValidator()
    return v.date_value("day", request.args.get("day"), required=False) or None


def _page(errors=None, values=None, status=200, day=None):
    summary = NutritionService.day_summary(current_user, day)
    defaults = {"meal_date": summary["day"].isoformat(), "serving_quantity": "1"}
    return render_template("meals/index.html", summary=summary,
                           foods=NutritionService.foods_for(current_user),
                           errors=errors or {}, values=values or defaults,
                           today=today_iso()), status


@bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    if request.method == "GET":
        return _page(day=_day_from_args())
    try:
        entry = NutritionService.log_meal(current_user, request.form)
    except ValidationError as e:
        return _page(e.errors, form_values(request.form), 400)
    flash(f"Added {entry.food_name_snapshot} ({float(entry.estimated_calories):g} kcal).", "success")
    return redirect(url_for("meals.index", day=entry.meal_date.isoformat()))


@bp.route("/entries/<int:entry_id>/edit", methods=["GET", "POST"])
@login_required
def edit(entry_id):
    entry = get_or_404(NutritionService.get_entry, current_user, entry_id)
    foods = NutritionService.foods_for(current_user)
    if request.method == "GET":
        values = {"meal_date": entry.meal_date.isoformat(), "meal_type": entry.meal_type,
                  "food_id": str(entry.food_id),
                  "serving_quantity": f"{float(entry.serving_quantity):g}",
                  "notes": entry.notes or ""}
        return render_template("meals/edit.html", entry=entry, foods=foods, errors={},
                               values=values)
    try:
        NutritionService.update_meal(current_user, entry_id, request.form)
    except ValidationError as e:
        return render_template("meals/edit.html", entry=entry, foods=foods, errors=e.errors,
                               values=form_values(request.form)), 400
    flash("Meal entry updated.", "success")
    return redirect(url_for("meals.index", day=request.form.get("meal_date")))


@bp.route("/entries/<int:entry_id>/delete", methods=["POST"])
@login_required
def delete(entry_id):
    entry = get_or_404(NutritionService.get_entry, current_user, entry_id)
    day = entry.meal_date.isoformat()
    NutritionService.delete_meal(current_user, entry_id)
    flash("Meal entry deleted.", "success")
    return redirect(url_for("meals.index", day=day))
