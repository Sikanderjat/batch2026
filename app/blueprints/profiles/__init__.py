from flask import Blueprint


bp = Blueprint("profiles", __name__, url_prefix="/profiles")


from app.blueprints.profiles import routes  # noqa: E402,F401
