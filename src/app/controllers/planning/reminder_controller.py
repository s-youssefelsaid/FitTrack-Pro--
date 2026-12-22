from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ...services.errors import ConflictError, ValidationError
from ...services.reminder_service import ReminderService
from ..base import get_or_404

bp = Blueprint("reminders", __name__, url_prefix="/reminders")


def _values(form):
    return {"reminder_type": form.get("reminder_type", ""), "reminder_time": form.get("reminder_time", ""),
            "label": form.get("label", ""), "days": [int(d) for d in form.getlist("days") if d.isdigit()]}


@bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    errors, values, status = {}, {"days": []}, 200
    if request.method == "POST":
        try:
            ReminderService.create(current_user, request.form)
            flash("Reminder saved.", "success")
            return redirect(url_for("reminders.index"))
        except ValidationError as e:
            errors, values, status = e.errors, _values(request.form), 400
        except ConflictError as e:
            flash(e.message, "error")
            errors, values, status = {"_form": e.message}, _values(request.form), 409
    return render_template("reminders/index.html", reminders=ReminderService.list(current_user),
                           errors=errors, values=values), status


@bp.route("/<int:reminder_id>/edit", methods=["GET", "POST"])
@login_required
def edit(reminder_id):
    r = get_or_404(ReminderService.get_owned, current_user, reminder_id)
    if request.method == "GET":
        values = {"reminder_type": r.reminder_type, "reminder_time": r.reminder_time.strftime("%H:%M"),
                  "label": r.label or "", "days": r.days}
        return render_template("reminders/edit.html", reminder=r, errors={}, values=values)
    try:
        ReminderService.update(current_user, reminder_id, request.form)
    except ValidationError as e:
        return render_template("reminders/edit.html", reminder=r, errors=e.errors,
                               values=_values(request.form)), 400
    flash("Reminder updated.", "success")
    return redirect(url_for("reminders.index"))


@bp.route("/<int:reminder_id>/status", methods=["POST"])
@login_required
def set_status(reminder_id):
    get_or_404(ReminderService.get_owned, current_user, reminder_id)
    active = request.form.get("active") == "1"
    ReminderService.set_active(current_user, reminder_id, active)
    flash("Reminder activated." if active else "Reminder deactivated.", "success")
    return redirect(url_for("reminders.index"))


@bp.route("/<int:reminder_id>/delete", methods=["POST"])
@login_required
def delete(reminder_id):
    get_or_404(ReminderService.get_owned, current_user, reminder_id)
    ReminderService.delete(current_user, reminder_id)
    flash("Reminder deleted.", "success")
    return redirect(url_for("reminders.index"))
