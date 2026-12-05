from flask import Blueprint, redirect, render_template, url_for
from flask_login import current_user, login_required

from ..repositories.goal_repository import GoalRepository
from ..services.weight_service import WeightService

bp = Blueprint("dashboard", __name__)


@bp.route("/")
def home():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    return redirect(url_for("auth.login"))


@bp.route("/dashboard")
@login_required
def index():
    return render_template("dashboard/index.html",
                           goals=GoalRepository.list_active(current_user.user_id),
                           latest_weight=WeightService.latest(current_user))
