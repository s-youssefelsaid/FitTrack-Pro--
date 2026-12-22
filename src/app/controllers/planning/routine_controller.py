from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ... import config as c
from ...services.errors import ConflictError, NotFoundError, ServiceError, ValidationError
from ...services.routine_service import FavoriteService, RoutineService, SharingService
from ...services.workout_service import WorkoutService
from ..base import form_values, get_or_404

bp = Blueprint("routines", __name__, url_prefix="/routines")


def _form(errors=None, values=None, rows=None, routine=None, status=200):
    return render_template("routines/form.html", errors=errors or {}, values=values or {},
                           rows=rows or [], routine=routine), status


@bp.route("/")
@login_required
def index():
    favorites, removed = FavoriteService.list_visible(current_user, request.args.get("fav_category"))
    if removed:
        flash(f"{removed} favorite(s) were removed because the routine is no longer shared with you.",
              "info")
    return render_template("routines/index.html",
                           routines=RoutineService.list_owned(current_user, request.args),
                           favorites=favorites, fav_ids=FavoriteService.ids(current_user),
                           args=request.args)


@bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    if request.method == "GET":
        return _form(rows=[{"name": "", "sets": "", "reps": "", "resistance": ""}])
    try:
        routine = RoutineService.create(current_user, request.form)
    except ValidationError as e:
        return _form(e.errors, form_values(request.form), WorkoutService.parse_exercises(request.form),
                     status=400)
    flash("Routine saved.", "success")
    return redirect(url_for("routines.detail", routine_id=routine.routine_id))


@bp.route("/<int:routine_id>")
@login_required
def detail(routine_id):
    routine = get_or_404(RoutineService.get_visible, current_user, routine_id)
    return render_template("routines/detail.html", routine=routine,
                           is_owner=routine.owner_user_id == current_user.user_id,
                           is_favorite=routine.routine_id in FavoriteService.ids(current_user))


@bp.route("/<int:routine_id>/edit", methods=["GET", "POST"])
@login_required
def edit(routine_id):
    routine = get_or_404(RoutineService.get_owned, current_user, routine_id)
    if request.method == "GET":
        values = {"title": routine.title, "category": routine.category,
                  "description": routine.description or ""}
        return _form(values=values, rows=RoutineService.as_workout_rows(routine), routine=routine)
    try:
        RoutineService.update(current_user, routine_id, request.form)
    except ValidationError as e:
        return _form(e.errors, form_values(request.form), WorkoutService.parse_exercises(request.form),
                     routine, 400)
    except ServiceError as e:
        flash(e.message, "error")
        return _form({}, form_values(request.form), WorkoutService.parse_exercises(request.form),
                     routine, 500)
    flash("Routine updated.", "success")
    return redirect(url_for("routines.detail", routine_id=routine_id))


@bp.route("/<int:routine_id>/delete", methods=["POST"])
@login_required
def delete(routine_id):
    get_or_404(RoutineService.get_owned, current_user, routine_id)
    RoutineService.delete(current_user, routine_id)
    flash("Routine deleted, together with its shares and favorites.", "success")
    return redirect(url_for("routines.index"))


@bp.route("/<int:routine_id>/favorite", methods=["POST"])
@login_required
def favorite(routine_id):
    try:
        on = FavoriteService.toggle(current_user, routine_id)
    except NotFoundError as e:
        flash(e.message, "error")
        return redirect(url_for("routines.index"))
    flash("Added to favorites." if on else "Removed from favorites.", "success")
    return redirect(request.form.get("next") or url_for("routines.detail", routine_id=routine_id))


@bp.route("/<int:routine_id>/share", methods=["GET", "POST"])
@login_required
def share(routine_id):
    routine, shares = get_or_404(SharingService.shares_for, current_user, routine_id)
    errors, values, status = {}, {}, 200
    if request.method == "POST":
        try:
            s = SharingService.share(current_user, routine_id, request.form.get("email"))
            flash(f"Shared with {s.recipient.email}.", "success")
            return redirect(url_for("routines.share", routine_id=routine_id))
        except ValidationError as e:
            errors, values, status = e.errors, {"email": request.form.get("email", "")}, 400
        except ConflictError as e:
            errors, values, status = {"email": e.message}, {"email": request.form.get("email", "")}, 409
    return render_template("routines/share.html", routine=routine, shares=shares, errors=errors,
                           values=values), status


@bp.route("/<int:routine_id>/share/<int:share_id>/revoke", methods=["POST"])
@login_required
def revoke(routine_id, share_id):
    get_or_404(SharingService.revoke, current_user, routine_id, share_id)
    flash("Sharing revoked. The recipient can no longer see this routine.", "success")
    return redirect(url_for("routines.share", routine_id=routine_id))


@bp.route("/shared")
@login_required
def shared():
    return render_template("routines/shared.html", routines=SharingService.shared_with(current_user),
                           fav_ids=FavoriteService.ids(current_user))


@bp.route("/<int:routine_id>/copy", methods=["POST"])
@login_required
def copy(routine_id):
    try:
        new = SharingService.copy(current_user, routine_id)
    except NotFoundError as e:
        flash(e.message, "error")
        return redirect(url_for("routines.shared"))
    flash(f"Copied as “{new.title}”. You can edit your copy.", "success")
    return redirect(url_for("routines.detail", routine_id=new.routine_id))


@bp.app_context_processor
def routine_constants():
    return {"routine_categories": c.ROUTINE_CATEGORIES}
