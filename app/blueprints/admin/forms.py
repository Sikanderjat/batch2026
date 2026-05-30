from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed
from flask_wtf.file import FileField
from wtforms import DateTimeLocalField
from wtforms import EmailField
from wtforms import StringField
from wtforms import SubmitField
from wtforms import TextAreaField
from wtforms.validators import DataRequired
from wtforms.validators import Email
from wtforms.validators import Length
from wtforms.validators import Optional


class AdminStudentForm(FlaskForm):
	name = StringField("Name", validators=[DataRequired(), Length(max=120)])
	email = EmailField("Email", validators=[DataRequired(), Email(), Length(max=255)])
	bio = TextAreaField("Bio", validators=[Optional(), Length(max=2000)])
	skills = TextAreaField("Skills JSON", validators=[Optional(), Length(max=10000)])
	company = StringField("Company", validators=[Optional(), Length(max=150)])
	location = StringField("Location", validators=[Optional(), Length(max=150)])
	instagram = StringField("Instagram", validators=[Optional(), Length(max=255)])
	linkedin = StringField("LinkedIn", validators=[Optional(), Length(max=255)])
	github = StringField("GitHub", validators=[Optional(), Length(max=255)])
	portfolio = StringField("Portfolio", validators=[Optional(), Length(max=255)])
	photo = FileField("Profile Photo", validators=[Optional(), FileAllowed(["jpg", "jpeg", "png", "webp", "gif"])])
	submit = SubmitField("Save Student")


class EventForm(FlaskForm):
	title = StringField("Title", validators=[DataRequired(), Length(max=255)])
	description = TextAreaField("Description", validators=[Optional(), Length(max=4000)])
	date = DateTimeLocalField("Date", validators=[DataRequired()], format="%Y-%m-%dT%H:%M")
	location = StringField("Location", validators=[Optional(), Length(max=255)])
	images = TextAreaField("Images JSON", validators=[Optional(), Length(max=10000)])
	event_image = FileField("Event Image", validators=[Optional(), FileAllowed(["jpg", "jpeg", "png", "webp", "gif"])])
	submit = SubmitField("Save Event")


class MemoryForm(FlaskForm):
	image = FileField("Image", validators=[Optional(), FileAllowed(["jpg", "jpeg", "png", "webp", "gif"])])
	image_path = StringField("Image Path", validators=[Optional(), Length(max=255)])
	category = StringField("Category", validators=[Optional(), Length(max=100)])
	caption = TextAreaField("Caption", validators=[Optional(), Length(max=2000)])
	submit = SubmitField("Save Memory")
