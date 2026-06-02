from datetime import datetime, timezone, timedelta
from urllib.parse import urlsplit

from flask import flash
from flask import redirect
from flask import render_template
from flask import request
from flask import session
from flask import url_for
from flask_login import current_user
from flask_login import login_required
from flask_login import login_user
from flask_login import logout_user
from sqlalchemy.exc import IntegrityError

from app.blueprints.auth import bp
from app.blueprints.auth.forms import ChangePasswordForm
from app.blueprints.auth.forms import LoginForm
from app.extensions import bcrypt
from app.extensions import limiter
from app.models.user import User, FailedLogin
from database.db import db

def _is_locked_out(email):
	record = FailedLogin.query.filter_by(email=email).first()
	if not record:
		return False
	lockout_until = record.lockout_until
	if lockout_until:
		if lockout_until.tzinfo is None:
			lockout_until = lockout_until.replace(tzinfo=timezone.utc)
		if datetime.now(timezone.utc) < lockout_until:
			return True
		else:
			# Lockout expired, reset attempts
			record.attempts = 0
			record.lockout_until = None
			db.session.commit()
	return False

def _record_failed_attempt(email):
	record = FailedLogin.query.filter_by(email=email).first()
	if not record:
		record = FailedLogin(email=email, attempts=0, lockout_until=None)
		db.session.add(record)
	record.attempts += 1
	is_locked = False
	if record.attempts >= 5:
		record.lockout_until = datetime.now(timezone.utc) + timedelta(minutes=15)
		is_locked = True
	db.session.commit()
	return is_locked

def _reset_failed_attempts(email):
	record = FailedLogin.query.filter_by(email=email).first()
	if record:
		db.session.delete(record)
		db.session.commit()


@bp.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute")
def login():
	if current_user.is_authenticated:
		return redirect(url_for("students.directory"))

	form = LoginForm()

	if form.validate_on_submit():
		normalized_email = form.email.data.strip().lower()
		password = form.password.data

		if _is_locked_out(normalized_email):
			record = FailedLogin.query.filter_by(email=normalized_email).first()
			lockout_until = record.lockout_until
			if lockout_until.tzinfo is None:
				lockout_until = lockout_until.replace(tzinfo=timezone.utc)
			remaining_time = lockout_until - datetime.now(timezone.utc)
			minutes = max(1, int(remaining_time.total_seconds() / 60))
			flash(f"Account temporarily locked due to too many failed login attempts. Please try again in {minutes} minutes.", "danger")
			return render_template("auth/login.html", form=form)

		user = User.query.filter_by(email=normalized_email).first()
		if not user or not bcrypt.check_password_hash(user.password, password):
			is_locked = _record_failed_attempt(normalized_email)
			if is_locked:
				flash("Too many failed login attempts. Your account has been locked for 15 minutes.", "danger")
			else:
				flash("Invalid email or password.", "danger")
			return render_template("auth/login.html", form=form)

		_reset_failed_attempts(normalized_email)

		if not user.is_approved:
			flash("Your account is pending admin approval.", "warning")
			return render_template("auth/login.html", form=form)

		login_user(user)
		session.permanent = True
		flash("Logged in successfully.", "success")

		next_url = request.args.get("next", "")
		if next_url and not urlsplit(next_url).netloc:
			return redirect(next_url)
		return redirect(url_for("students.directory"))

	return render_template("auth/login.html", form=form)


@bp.route("/change-password", methods=["GET", "POST"])
@login_required
@limiter.limit("10 per minute")
def change_password():
	form = ChangePasswordForm()

	if form.validate_on_submit():
		if form.new_password.data != form.confirm_password.data:
			flash("New password and confirmation do not match.", "danger")
			return render_template("auth/change_password.html", form=form)

		if not bcrypt.check_password_hash(current_user.password, form.current_password.data):
			flash("Current password is incorrect.", "danger")
			return render_template("auth/change_password.html", form=form)

		try:
			current_user.password = bcrypt.generate_password_hash(form.new_password.data).decode("utf-8")
			current_user.must_change_password = False
			db.session.commit()
		except IntegrityError:
			db.session.rollback()
			flash("Password update failed due to a data constraint. Please try again.", "danger")
			return render_template("auth/change_password.html", form=form)

		flash("Password updated successfully.", "success")
		return redirect(url_for("students.directory"))

	return render_template("auth/change_password.html", form=form)


@bp.post("/logout")
@login_required
def logout():
	logout_user()
	flash("You have been logged out.", "info")
	return redirect(url_for("auth.login"))
