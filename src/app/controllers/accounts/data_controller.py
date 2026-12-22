from flask import Blueprint, Response, abort, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, logout_user

from ...services.account_service import AccountService
from ...services.errors import NotFoundError, ValidationError
from ...services.export_service import ExportService

bp = Blueprint("account", __name__, url_prefix="/account")


@bp.route("/export")
@login_required
def export():
    return render_template("account/export.html")


@bp.route("/export/<kind>.csv")
@login_required
def export_csv(kind):
    try:
        filename, text, _ = ExportService.csv(current_user, kind)
    except NotFoundError:
        abort(404)
    return Response(text, mimetype="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@bp.route("/delete", methods=["GET", "POST"])
@login_required
def delete():
    if request.method == "GET":
        return render_template("account/delete.html", errors={})
    try:
        AccountService.delete_account(current_user, request.form)
    except ValidationError as e:
        return render_template("account/delete.html", errors=e.errors), 400
    logout_user()
    session.clear()
    flash("Your account and all its data were deleted.", "info")
    return redirect(url_for("auth.login"))
