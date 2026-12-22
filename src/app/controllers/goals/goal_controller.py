from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ...services.errors import ConflictError, ValidationError
from ...services.goal_service import GoalService
from ...services.progress_service import ProgressService
from ..base import form_values, get_or_404, render_form, today_iso

bp = Blueprint("goals", __name__, url_prefix="/goals")


@bp.route("/")
@login_required
def index():
    goals = GoalService.list_goals(current_user)
    progress = {p.goal.goal_id: p for p in ProgressService.active_progress(current_user)}
    return render_template("goals/list.html", goals=goals, progress=progress)


@bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    if request.method == "GET":
        return render_template("goals/form.html", errors={}, goal=None,
                               values={"start_date": today_iso(),
                                       "goal_type": request.args.get("type", "")})
    try:
        GoalService.create_goal(current_user, request.form)
    except ValidationError as e:
        return render_form("goals/form.html", e.errors, form_values(request.form), goal=None)
    except ConflictError as e:
        flash(e.message, "error")
        return render_form("goals/form.html", {"goal_type": e.message},
                           form_values(request.form), goal=None)
    flash("Goal created.", "success")
    return redirect(url_for("goals.index"))


@bp.route("/<int:goal_id>/edit", methods=["GET", "POST"])
@login_required
def edit(goal_id):
    goal = get_or_404(GoalService.get_owned, current_user, goal_id)
    if request.method == "GET":
        values = {"title": goal.title, "target_value": f"{float(goal.target_value):g}",
                  "start_date": goal.start_date.isoformat(),
                  "end_date": goal.end_date.isoformat() if goal.end_date else "",
                  "goal_type": goal.goal_type}
        return render_template("goals/form.html", errors={}, values=values, goal=goal)
    try:
        GoalService.update_goal(current_user, goal_id, request.form)
    except ValidationError as e:
        values = form_values(request.form) | {"goal_type": goal.goal_type}
        return render_form("goals/form.html", e.errors, values, goal=goal)
    flash("Goal updated.", "success")
    return redirect(url_for("goals.index"))


@bp.route("/<int:goal_id>/status", methods=["POST"])
@login_required
def set_status(goal_id):
    get_or_404(GoalService.get_owned, current_user, goal_id)
    active = request.form.get("active") == "1"
    try:
        GoalService.set_active(current_user, goal_id, active)
        flash("Goal reactivated." if active else "Goal deactivated.", "success")
    except ConflictError as e:
        flash(e.message, "error")
    return redirect(url_for("goals.index"))
