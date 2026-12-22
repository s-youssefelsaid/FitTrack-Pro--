from flask import Blueprint, render_template
from flask_login import current_user, login_required

from ...services.insight_service import InsightService

bp = Blueprint("records", __name__, url_prefix="/records")


@bp.route("/")
@login_required
def index():
    return render_template("records/index.html", records=InsightService.personal_records(current_user),
                           longest=InsightService.longest_by_activity(current_user),
                           streaks=InsightService.streaks(current_user))
