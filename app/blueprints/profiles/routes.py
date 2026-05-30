from flask import abort
from flask import redirect
from flask import url_for
from flask_login import current_user
from flask_login import login_required

from app.blueprints.profiles import bp


@bp.get("/edit")
@login_required
def edit_profile():
	student = getattr(current_user, "student", None)
	if student is None:
		abort(404)

	return redirect(url_for("students.edit_own_profile", username=student.username))
