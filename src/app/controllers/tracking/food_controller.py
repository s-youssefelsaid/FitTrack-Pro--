from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ...services.errors import ConflictError, ValidationError
from ...services.nutrition_service import NutritionService
from ..base import form_values, get_or_404

bp = Blueprint("foods", __name__, url_prefix="/foods")


def _page(errors=None, values=None, confirm=None, status=200):
    return render_template("foods/index.html", foods=NutritionService.foods_for(current_user),
                           errors=errors or {}, values=values or {}, confirm=confirm), status


@bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    if request.method == "GET":
        return _page(values={"food_name": request.args.get("name", "")})
    try:
        food = NutritionService.add_custom_food(current_user, request.form)
    except ValidationError as e:
        return _page(e.errors, form_values(request.form), status=400)
    except ConflictError as e:
        return _page(values=form_values(request.form), confirm=e.message, status=409)
    flash(f"Custom food '{food.food_name}' added. You can now select it in Log Meal.", "success")
    return redirect(url_for("meals.index"))


@bp.route("/<int:food_id>/edit", methods=["GET", "POST"])
@login_required
def edit(food_id):
    food = get_or_404(NutritionService.get_custom, current_user, food_id)

    def fmt(x):
        return "" if x is None else f"{float(x):g}"

    if request.method == "GET":
        values = {"food_name": food.food_name, "serving_description": food.serving_description,
                  "calories_per_serving": fmt(food.calories_per_serving),
                  "protein_g": fmt(food.protein_g), "carbs_g": fmt(food.carbs_g),
                  "fat_g": fmt(food.fat_g)}
        return render_template("foods/edit.html", food=food, errors={}, values=values,
                               confirm=None)
    try:
        NutritionService.update_custom_food(current_user, food_id, request.form)
    except ValidationError as e:
        return render_template("foods/edit.html", food=food, errors=e.errors,
                               values=form_values(request.form), confirm=None), 400
    except ConflictError as e:
        return render_template("foods/edit.html", food=food, errors={},
                               values=form_values(request.form), confirm=e.message), 409
    flash("Custom food updated. Earlier meal entries keep their original values.", "success")
    return redirect(url_for("foods.index"))
