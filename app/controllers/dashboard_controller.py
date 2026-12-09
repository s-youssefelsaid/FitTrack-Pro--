from flask import Blueprint, redirect, render_template, url_for
from flask_login import current_user, login_required

from ..services.nutrition_service import NutritionService
from ..services.progress_service import ProgressService
from ..services.weight_service import WeightService
from ..services.workout_service import WorkoutService

bp = Blueprint("dashboard", __name__)


@bp.route("/")
def home():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    return redirect(url_for("auth.login"))


@bp.route("/dashboard")
@login_required
def index():
    return render_template(
        "dashboard/index.html",
        progress=ProgressService.active_progress(current_user),
        nutrition=NutritionService.day_summary(current_user),
        recent=WorkoutService.recent(current_user, 5),
        latest_weight=WeightService.latest(current_user),
    )
