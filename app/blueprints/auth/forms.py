import re

from flask_wtf import FlaskForm
from wtforms import EmailField
from wtforms import PasswordField
from wtforms import StringField
from wtforms import SubmitField
from wtforms.validators import DataRequired
from wtforms.validators import Email
from wtforms.validators import Length
from wtforms.validators import ValidationError


def _validate_password_complexity(form, field):
	"""Require mixed case, digit, and special character."""
	password = field.data or ""
	errors = []
	if not re.search(r"[A-Z]", password):
		errors.append("one uppercase letter")
	if not re.search(r"[a-z]", password):
		errors.append("one lowercase letter")
	if not re.search(r"\d", password):
		errors.append("one digit")
	if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
		errors.append("one special character (!@#$%^&*...)")
	if errors:
		raise ValidationError(f"Password must contain at least: {', '.join(errors)}.")


class LoginForm(FlaskForm):
	email = EmailField("Email", validators=[DataRequired(), Email(), Length(max=255)])
	password = PasswordField("Password", validators=[DataRequired(), Length(max=255)])
	submit = SubmitField("Sign In")


class ChangePasswordForm(FlaskForm):
	current_password = PasswordField("Current Password", validators=[DataRequired(), Length(max=255)])
	new_password = PasswordField("New Password", validators=[DataRequired(), Length(min=8, max=255), _validate_password_complexity])
	confirm_password = PasswordField("Confirm New Password", validators=[DataRequired(), Length(min=8, max=255)])
	submit = SubmitField("Change Password")
