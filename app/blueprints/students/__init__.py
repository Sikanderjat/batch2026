from flask import Blueprint


bp = Blueprint("students", __name__, url_prefix="/students")


from app.blueprints.students import routes  # noqa: E402,F401
