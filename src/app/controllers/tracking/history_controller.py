from flask import Blueprint, render_template, request
from flask_login import current_user, login_required

from ...services.errors import ValidationError
from ...services.history_service import HistoryService

bp = Blueprint("history", __name__, url_prefix="/history")


@bp.route("/")
@login_required
def index():
    tab = "meals" if request.args.get("tab") == "meals" else "workouts"
    errors, result = {}, None
    try:
        result = HistoryService.search(current_user, request.args, tab)
    except ValidationError as e:
        errors = e.errors
    args = request.args.to_dict()
    args.pop("page", None)
    return render_template("history/index.html", tab=tab, result=result, errors=errors,
                           args=args), (400 if errors else 200)
