from flask import Blueprint, flash, redirect, url_for
from flask_login import current_user, login_required

from ...services.coach_service import CoachService
from ..base import get_or_404

bp = Blueprint("coach", __name__, url_prefix="/coach")


@bp.route("/<int:rec_id>/dismiss", methods=["POST"])
@login_required
def dismiss(rec_id):
    get_or_404(CoachService.dismiss, current_user, rec_id)
    flash("Suggestion dismissed. It will not be shown again for 14 days.", "success")
    return redirect(url_for("dashboard.index"))
