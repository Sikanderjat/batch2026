import logging
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, request
from flask import render_template
from flask import redirect
from flask import url_for
from flask_login import current_user

from app.extensions import bcrypt
from app.extensions import csrf
from app.extensions import limiter
from app.extensions import login_manager
from app.extensions import moment
from app.extensions import socketio
from app.extensions import migrate
from config import get_config_class
from database.db import db


def create_app(config_object=None) -> Flask:
	load_dotenv()

	app = Flask(__name__, instance_relative_config=True)
	app.config.from_object(config_object or get_config_class())
	app.config.setdefault("SQLALCHEMY_TRACK_MODIFICATIONS", False)
	app.config.setdefault("MAX_CONTENT_LENGTH", 5 * 1024 * 1024)

	Path(app.instance_path).mkdir(parents=True, exist_ok=True)
	configure_logging(app)

	db.init_app(app)
	migrate.init_app(app, db)
	bcrypt.init_app(app)
	csrf.init_app(app)
	login_manager.init_app(app)
	limiter.init_app(app)
	moment.init_app(app)
	socketio.init_app(app)

	from app.extensions import init_redis
	init_redis(app)

	login_manager.login_view = "auth.login"
	login_manager.login_message_category = "warning"

	@login_manager.user_loader
	def load_user(user_id):
		from app.models.user import User

		return User.query.get(int(user_id))

	register_blueprints(app)
	register_root_routes(app)
	register_template_context(app)
	register_security_hooks(app)
	register_error_handlers(app)
	configure_cache_headers(app)
	configure_security_headers(app)

	return app


def register_root_routes(app: Flask) -> None:
	@app.get("/")
	def index():
		if current_user.is_authenticated:
			return redirect(url_for("students.home"))
		return redirect(url_for("auth.login"))

	@app.get("/health")
	def health_check():
		try:
			db.session.execute(db.text('SELECT 1'))
			from app.extensions import redis_client
			if redis_client:
				redis_client.ping()
			return {"status": "healthy", "database": "up", "redis": "up" if redis_client else "not configured"}, 200
		except Exception as e:
			app.logger.error(f"Health check failed: {e}")
			return {"status": "unhealthy", "error": "Service unavailable"}, 503


def register_blueprints(app: Flask) -> None:
	from app.blueprints.admin import bp as admin_bp
	from app.blueprints.auth import bp as auth_bp
	from app.blueprints.chat import bp as chat_bp
	from app.blueprints.profiles import bp as profiles_bp
	from app.blueprints.students import bp as students_bp

	app.register_blueprint(auth_bp)
	app.register_blueprint(students_bp)
	app.register_blueprint(profiles_bp)
	app.register_blueprint(admin_bp)
	app.register_blueprint(chat_bp)

	# Import chat socket events so handlers are registered with socketio
	import app.chat_events  # noqa: F401


def register_template_context(app: Flask) -> None:
	@app.context_processor
	def inject_security_context():
		return {
			"csrf_enabled": app.config.get("WTF_CSRF_ENABLED", True),
			"current_user": current_user,
		}


def register_security_hooks(app: Flask) -> None:
	@app.before_request
	def enforce_first_login_password_change():
		if not current_user.is_authenticated:
			return None

		if not getattr(current_user, "must_change_password", False):
			return None

		if request.endpoint is None:
			return None

		if request.endpoint == "static":
			return None

		allowed_paths = {
			url_for("auth.change_password"),
			url_for("auth.logout"),
			url_for("auth.login"),
		}

		normalized_path = request.path.rstrip("/") or "/"
		normalized_allowed = {path.rstrip("/") or "/" for path in allowed_paths}

		if normalized_path not in normalized_allowed:
			return redirect(url_for("auth.change_password"))

		return None


def register_error_handlers(app: Flask) -> None:
	from flask import render_template
	from database.db import db
	
	@app.errorhandler(404)
	def not_found_error(error):
		return render_template("errors/404.html"), 404

	@app.errorhandler(500)
	def internal_error(error):
		db.session.rollback()
		return render_template("errors/500.html"), 500

def configure_cache_headers(app: Flask) -> None:
	@app.after_request
	def add_cache_headers(response):
		static_prefix = f"{app.static_url_path}/"
		if request.path.startswith(static_prefix):
			response.headers["Cache-Control"] = "public, max-age=3600"
		else:
			response.headers.setdefault("Cache-Control", "no-store")
		return response


def configure_security_headers(app: Flask) -> None:
	import secrets
	from flask import g

	@app.before_request
	def generate_nonce():
		g.csp_nonce = secrets.token_urlsafe(16)

	@app.context_processor
	def inject_nonce():
		return dict(csp_nonce=lambda: getattr(g, 'csp_nonce', ''))

	@app.after_request
	def add_security_headers(response):
		nonce = getattr(g, 'csp_nonce', '')
		csp_policies = {
			"default-src": "'self'",
			"script-src": f"'self' 'nonce-{nonce}' https://cdn.tailwindcss.com https://cdn.socket.io",
			"style-src": f"'self' 'nonce-{nonce}' https://fonts.googleapis.com",
			"font-src": "'self' https://fonts.gstatic.com",
			"img-src": "'self' data: http: https:",
			"connect-src": "'self' ws: wss:",
			"frame-ancestors": "'none'",
			"object-src": "'none'",
		}
		csp_value = "; ".join(f"{k} {v}" for k, v in csp_policies.items())
		response.headers["Content-Security-Policy"] = csp_value
		response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains; preload"
		response.headers["X-Frame-Options"] = "DENY"
		response.headers["X-Content-Type-Options"] = "nosniff"
		response.headers["X-XSS-Protection"] = "1; mode=block"
		response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
		return response


def register_error_handlers(app: Flask) -> None:
	@app.errorhandler(403)
	def forbidden(_error):
		return render_template("403.html"), 403

	@app.errorhandler(404)
	def not_found(_error):
		return render_template("404.html"), 404

	@app.errorhandler(500)
	def internal_error(_error):
		db.session.rollback()
		return render_template("500.html"), 500


def configure_logging(app: Flask) -> None:
	if app.logger.handlers:
		return

	log_level_name = app.config.get("LOG_LEVEL", "INFO")
	log_level = getattr(logging, str(log_level_name).upper(), logging.INFO)
	app.logger.setLevel(log_level)

	import json
	class StructuredFormatter(logging.Formatter):
		def format(self, record):
			log_data = {
				"timestamp": self.formatTime(record, self.datefmt),
				"level": record.levelname,
				"name": record.name,
				"message": record.getMessage(),
			}
			if record.exc_info:
				log_data["exception"] = self.formatException(record.exc_info)
			from flask import has_request_context, request
			if has_request_context():
				log_data["path"] = request.path
				log_data["method"] = request.method
				log_data["ip"] = request.remote_addr
			return json.dumps(log_data)

	handler = logging.StreamHandler()
	handler.setLevel(log_level)
	handler.setFormatter(StructuredFormatter())
	app.logger.addHandler(handler)
	app.logger.propagate = False
