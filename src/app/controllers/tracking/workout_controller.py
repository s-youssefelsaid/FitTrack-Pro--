from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ...services.errors import NotFoundError, ServiceError, ValidationError
from ...services.routine_service import RoutineService
from ...services.workout_service import WorkoutService
from ..base import form_values, get_or_404, today_iso

bp = Blueprint("workouts", __name__, url_prefix="/workouts")


def _rows_from_workout(w):
    return [{"name": e.exercise_name, "sets": e.sets, "reps": e.repetitions,
             "resistance": "" if e.resistance is None else f"{float(e.resistance):g}",
             "notes": e.notes or ""} for e in w.exercises]


def _form(errors=None, values=None, rows=None, workout=None, status=200):
    return render_template("workouts/form.html", errors=errors or {}, values=values or {},
                           rows=rows or [], workout=workout,
                           recent=WorkoutService.recent(current_user, 5)), status


@bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    if request.method == "GET":
        values, rows = {"workout_date": today_iso()}, []
        if request.args.get("routine", "").isdigit():
            try:
                routine = RoutineService.get_visible(current_user, int(request.args["routine"]))
                rows = RoutineService.as_workout_rows(routine)
                values.update(routine_id=routine.routine_id, notes=f"From routine: {routine.title}",
                              activity_type="Strength Training" if routine.category == "Strength" else "")
            except NotFoundError:
                pass
        return _form(values=values, rows=rows)
    try:
        WorkoutService.log_workout(current_user, request.form)
    except ValidationError as e:
        return _form(e.errors, form_values(request.form),
                     WorkoutService.parse_exercises(request.form), status=400)
    except ServiceError as e:
        flash(e.message, "error")
        return _form({}, form_values(request.form), WorkoutService.parse_exercises(request.form),
                     status=500)
    flash("Workout saved.", "success")
    return redirect(url_for("history.index", tab="workouts"))


@bp.route("/<int:workout_id>")
@login_required
def detail(workout_id):
    w = get_or_404(WorkoutService.get_owned, current_user, workout_id)
    return render_template("workouts/detail.html", workout=w)


@bp.route("/<int:workout_id>/edit", methods=["GET", "POST"])
@login_required
def edit(workout_id):
    w = get_or_404(WorkoutService.get_owned, current_user, workout_id)
    if request.method == "GET":
        values = {"workout_date": w.workout_date.isoformat(), "activity_type": w.activity_type,
                  "duration_minutes": w.duration_minutes, "notes": w.notes or ""}
        return _form(values=values, rows=_rows_from_workout(w), workout=w)
    try:
        WorkoutService.update_workout(current_user, workout_id, request.form)
    except ValidationError as e:
        return _form(e.errors, form_values(request.form),
                     WorkoutService.parse_exercises(request.form), workout=w, status=400)
    flash("Workout updated.", "success")
    return redirect(url_for("workouts.detail", workout_id=workout_id))


@bp.route("/<int:workout_id>/delete", methods=["POST"])
@login_required
def delete(workout_id):
    get_or_404(WorkoutService.get_owned, current_user, workout_id)
    WorkoutService.delete_workout(current_user, workout_id)
    flash("Workout deleted.", "success")
    return redirect(url_for("history.index", tab="workouts"))
