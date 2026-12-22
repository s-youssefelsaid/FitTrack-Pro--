from datetime import date

from flask import Blueprint, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ...services.analytics_service import AnalyticsService
from ...services.coach_service import CoachService
from ...services.errors import ValidationError
from ...services.insight_service import InsightService
from ...services.period_service import PeriodService
from ...services.reminder_service import ReminderService
from ...services.validator import InputValidator

bp = Blueprint("dashboard", __name__)


@bp.route("/")
def home():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    return redirect(url_for("auth.login"))


@bp.route("/dashboard")
@login_required
def index():
    errors = {}
    v = InputValidator()
    day = v.date_value("day", request.args.get("day"), required=False, label="Day") or date.today()
    errors.update(v.errors)
    try:
        period = PeriodService.resolve(request.args)
    except ValidationError as e:
        errors.update(e.errors)
        period = PeriodService.preset("this_week", date.today())
    return render_template(
        "dashboard/index.html",
        summary=AnalyticsService.day_summary(current_user, day),
        charts=AnalyticsService.charts(current_user, period),
        period=period,
        args=request.args,
        errors=errors,
        due_reminders=ReminderService.due(current_user,
                                          ReminderService.local_now(request.cookies.get("tz_offset"))),
        coach=CoachService.suggestions(current_user),
        streaks=InsightService.streaks(current_user, day),
    ), (400 if errors else 200)
