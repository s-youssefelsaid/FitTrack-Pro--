from flask import Blueprint, render_template, request
from flask_login import current_user, login_required

from ...services.errors import ValidationError
from ...services.period_service import PeriodService
from ...services.report_service import ReportService

bp = Blueprint("reports", __name__, url_prefix="/reports")


@bp.route("/")
@login_required
def index():
    try:
        period = PeriodService.resolve(request.args, default="last_30")
    except ValidationError as e:
        return render_template("reports/index.html", report=None, errors=e.errors,
                               args=request.args), 400
    return render_template("reports/index.html", report=ReportService.build(current_user, period),
                           errors={}, args=request.args)
