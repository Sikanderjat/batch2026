from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed
from flask_wtf.file import FileField
from wtforms import BooleanField
from wtforms import StringField
from wtforms import SubmitField
from wtforms import TextAreaField
from wtforms.validators import DataRequired
from wtforms.validators import Length
from wtforms.validators import Optional


class EditProfileForm(FlaskForm):
	bio = TextAreaField("Bio", validators=[Optional(), Length(max=2000)])
	skills = TextAreaField("Skills JSON", validators=[Optional(), Length(max=10000)])
	status = StringField("Status", validators=[Optional(), Length(max=100)])
	company = StringField("Company", validators=[Optional(), Length(max=150)])
	location = StringField("Location", validators=[Optional(), Length(max=150)])
	instagram = StringField("Instagram", validators=[Optional(), Length(max=255)])
	linkedin = StringField("LinkedIn", validators=[Optional(), Length(max=255)])
	github = StringField("GitHub", validators=[Optional(), Length(max=255)])
	portfolio = StringField("Portfolio", validators=[Optional(), Length(max=255)])
	photo = FileField("Profile Photo", validators=[Optional(), FileAllowed(["jpg", "jpeg", "png", "webp", "gif"])])
	submit = SubmitField("Save Changes")


class WallMessageForm(FlaskForm):
	message_text = TextAreaField("Message", validators=[DataRequired(), Length(min=2, max=2000)])
	is_anonymous = BooleanField("Post as Anonymous")
	submit = SubmitField("Leave Message")
