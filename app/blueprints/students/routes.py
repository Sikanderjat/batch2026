import json
import os

from flask import current_app, abort
from flask import flash
from flask import redirect
from flask import render_template
from flask import request
from flask import url_for
from flask_login import current_user
from flask_login import login_required
from markupsafe import escape
from sqlalchemy import or_, and_
from sqlalchemy.exc import IntegrityError

from app.blueprints.students import bp
from app.blueprints.students.forms import EditProfileForm
from app.blueprints.students.forms import WallMessageForm
from app.models.event import Event
from app.models.memory import Memory
from app.models.student import Student
from app.models.user import User
from app.models.wall_message import WallMessage
from app.models.profile_edit_request import UpdateRequest
from app.security.upload_security import UploadValidationError
from app.security.upload_security import save_validated_upload
from app.utils.url import sanitize_url
from database.db import db


EDITABLE_FIELDS = (
	"bio",
	"status",
	"skills",
	"company",
	"location",
	"instagram",
	"linkedin",
	"github",
	"portfolio",
)

ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp", "gif"}
ALLOWED_IMAGE_MIME_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}


def _parse_skills_dict(raw_skills):
	if not raw_skills:
		return {}

	try:
		parsed = json.loads(raw_skills)
	except (TypeError, ValueError):
		return {}

	return parsed if isinstance(parsed, dict) else {}


def _skills_match(skills_dict, needle):
	if not needle:
		return True
	if not isinstance(skills_dict, dict):
		return False

	searchable_blob = json.dumps(skills_dict, ensure_ascii=True).lower()
	return needle.lower() in searchable_blob


def _coerce_per_page(raw_per_page):
	try:
		return max(1, min(int(raw_per_page), 100))
	except (TypeError, ValueError):
		return 12


def _upload_root(subfolder):
	return os.path.abspath(os.path.join(bp.root_path, "..", "..", "static", "uploads", subfolder))


def _safe_remove_old_photo(relative_path, upload_root):
	"""Delete old photo file if it exists, to prevent storage bloat."""
	if not relative_path:
		return
	if relative_path == "default-avatar.png":
		return

	resolved_path = os.path.abspath(os.path.join(upload_root, relative_path))
	resolved_root = os.path.abspath(upload_root)
	if os.path.commonpath([resolved_path, resolved_root]) != resolved_root:
		return

	if os.path.exists(resolved_path):
		os.remove(resolved_path)


def _sanitize(value):
	"""Strip and sanitize value for database storage."""
	if value is None:
		return None
	stripped = str(value).strip()
	return stripped if stripped else None


@bp.get("/home")
@login_required
def home():
	return render_template("students/home.html")


@bp.get("/")
@login_required
def directory():
	search = (request.args.get("search") or "").strip()
	skills_query = (request.args.get("skills") or "").strip()
	page = max(request.args.get("page", 1, type=int), 1)
	per_page = _coerce_per_page(request.args.get("per_page", 12))

	base_query = Student.query.filter_by(is_deleted=False)
	if search:
		# Escape wildcard characters for LIKE clause
		escaped_search = search.replace("%", "\\%").replace("_", "\\_")
		like_term = f"%{escaped_search}%"
		base_query = base_query.filter(or_(Student.name.ilike(like_term, escape="\\"), Student.company.ilike(like_term, escape="\\")))

	if skills_query:
		# Escape wildcard characters for LIKE clause
		escaped_skills = skills_query.replace("%", "\\%").replace("_", "\\_")
		like_term = f"%{escaped_skills}%"
		base_query = base_query.filter(Student.skills.ilike(like_term, escape="\\"))

	pagination = base_query.order_by(Student.name.asc()).paginate(page=page, per_page=per_page, error_out=False)
	return render_template(
		"students/directory.html",
		students=pagination.items,
		page=pagination.page,
		per_page=pagination.per_page,
		total=pagination.total,
		total_pages=pagination.pages,
		search=search,
		skills_query=skills_query,
		in_memory_filter=False,
	)


@bp.get("/<string:username>")
@login_required
def profile_detail(username):
	student = Student.query.filter_by(username=username).first_or_404()
	if student.is_deleted:
		abort(404)

	skills_dict = _parse_skills_dict(student.skills)
	return render_template("students/profile.html", student=student, skills=skills_dict)


@bp.route("/<string:username>/edit", methods=["GET", "POST"])
@login_required
def edit_own_profile(username):
	"""Direct profile editing — no approval gate.

	Students can edit their own profile fields + upload photo.
	Admins can also reach this route, but admins use the dedicated
	admin_edit_student route for full-field editing (name, email, etc.).
	"""
	student = Student.query.filter_by(username=username).first_or_404()

	if student.is_deleted:
		abort(403)

	# Only the profile owner or an admin can edit
	is_owner = student.user_id == current_user.id
	is_admin = getattr(current_user, "role", None) == "admin"
	if not is_owner and not is_admin:
		abort(403)

	form = EditProfileForm()

	if request.method == "GET":
		form.bio.data = student.bio or ""
		form.status.data = student.status or ""
		form.company.data = student.company or ""
		form.location.data = student.location or ""
		form.instagram.data = student.instagram or ""
		form.linkedin.data = student.linkedin or ""
		form.github.data = student.github or ""
		form.portfolio.data = student.portfolio or ""

		skills_dict = _parse_skills_dict(student.skills)
		form.skills.data = json.dumps(skills_dict, ensure_ascii=True, indent=2) if skills_dict else "{}"

	if form.validate_on_submit():
		try:
			parsed_skills = json.loads(form.skills.data or "{}")
		except ValueError:
			flash("Skills must be valid JSON.", "danger")
			return render_template("profiles/edit_profile.html", form=form, student=student)

		if not isinstance(parsed_skills, dict):
			flash("Skills JSON must be an object/dictionary.", "danger")
			return render_template("profiles/edit_profile.html", form=form, student=student)

		# Determine if direct update or moderated update
		if is_admin:
			# Direct update
			student.bio = _sanitize(form.bio.data)
			student.status = _sanitize(form.status.data)
			student.company = _sanitize(form.company.data)
			student.location = _sanitize(form.location.data)
			student.instagram = sanitize_url(form.instagram.data)
			student.linkedin = sanitize_url(form.linkedin.data)
			student.github = sanitize_url(form.github.data)
			student.portfolio = sanitize_url(form.portfolio.data)
			student.skills = json.dumps(parsed_skills, ensure_ascii=True)

			# Handle photo upload
			upload = request.files.get("photo")
			old_photo = None
			if upload and upload.filename:
				try:
					saved_name = save_validated_upload(
						upload,
						_upload_root("profile_photos"),
						ALLOWED_IMAGE_EXTENSIONS,
						ALLOWED_IMAGE_MIME_TYPES,
					)
					old_photo = student.photo
					student.photo = saved_name
				except UploadValidationError as exc:
					current_app.logger.error(f"Operation failed: {exc}")
					flash("An error occurred while processing your request.", "danger")
					return render_template("profiles/edit_profile.html", form=form, student=student)

			try:
				db.session.commit()
				if old_photo:
					_safe_remove_old_photo(old_photo, _upload_root("profile_photos"))
			except IntegrityError:
				db.session.rollback()
				flash("Could not save profile changes due to a data constraint. Please retry.", "danger")
				return render_template("profiles/edit_profile.html", form=form, student=student)

			flash("Profile updated successfully.", "success")
			return redirect(url_for("students.profile_detail", username=student.username))

		else:
			# Moderated update queueing
			existing_pending = UpdateRequest.query.filter_by(student_id=student.id, status="pending").first()
			if existing_pending:
				flash("You already have a pending profile update request. Please wait for an admin to review it before submitting another.", "warning")
				return render_template("profiles/edit_profile.html", form=form, student=student)

			updated_data = {
				"bio": _sanitize(form.bio.data),
				"status": _sanitize(form.status.data),
				"company": _sanitize(form.company.data),
				"location": _sanitize(form.location.data),
				"instagram": sanitize_url(form.instagram.data),
				"linkedin": sanitize_url(form.linkedin.data),
				"github": sanitize_url(form.github.data),
				"portfolio": sanitize_url(form.portfolio.data),
				"skills": json.dumps(parsed_skills, ensure_ascii=True),
			}

			# Handle photo upload
			upload = request.files.get("photo")
			if upload and upload.filename:
				try:
					saved_name = save_validated_upload(
						upload,
						_upload_root("profile_photos"),
						ALLOWED_IMAGE_EXTENSIONS,
						ALLOWED_IMAGE_MIME_TYPES,
					)
					updated_data["photo"] = saved_name
				except UploadValidationError as exc:
					current_app.logger.error(f"Operation failed: {exc}")
					flash("An error occurred while processing your request.", "danger")
					return render_template("profiles/edit_profile.html", form=form, student=student)

			new_request = UpdateRequest(
				student_id=student.id,
				updated_data=json.dumps(updated_data),
				status="pending",
			)
			db.session.add(new_request)

			try:
				db.session.commit()
			except IntegrityError:
				db.session.rollback()
				if updated_data.get("photo"):
					_safe_remove_old_photo(updated_data["photo"], _upload_root("profile_photos"))
				flash("Could not submit profile update due to a database constraint.", "danger")
				return render_template("profiles/edit_profile.html", form=form, student=student)

			flash("Your profile edits have been submitted to the admin moderation queue for approval.", "info")
			return redirect(url_for("students.profile_detail", username=student.username))

	return render_template("profiles/edit_profile.html", form=form, student=student)


@bp.post("/<string:username>/delete-photo")
@login_required
def delete_photo(username):
	"""Remove the profile photo for a student."""
	student = Student.query.filter_by(username=username).first_or_404()

	if student.is_deleted:
		abort(403)

	is_owner = student.user_id == current_user.id
	is_admin = getattr(current_user, "role", None) == "admin"
	if not is_owner and not is_admin:
		abort(403)

	old_photo = student.photo
	if old_photo:
		student.photo = None
		try:
			db.session.commit()
			_safe_remove_old_photo(old_photo, _upload_root("profile_photos"))
			flash("Profile photo removed.", "success")
		except IntegrityError:
			db.session.rollback()
			flash("Could not remove photo. Please try again.", "danger")
	else:
		flash("No photo to remove.", "info")

	return redirect(url_for("students.edit_own_profile", username=student.username))


@bp.get("/memories")
@login_required
def memories_gallery():
	page = max(request.args.get("page", 1, type=int), 1)
	per_page = _coerce_per_page(request.args.get("per_page", 12))
	category = (request.args.get("category") or "").strip()

	query = (
		Memory.query.join(User, Memory.uploaded_by == User.id)
		.outerjoin(Student, Student.user_id == User.id)
		.filter(or_(Student.id.is_(None), Student.is_deleted.is_(False)))
	)

	if category:
		query = query.filter(Memory.category.ilike(f"%{category}%"))

	pagination = query.order_by(Memory.created_at.desc()).paginate(page=page, per_page=per_page, error_out=False)
	return render_template(
		"students/memories_gallery.html",
		memories=pagination.items,
		page=pagination.page,
		per_page=pagination.per_page,
		total=pagination.total,
		total_pages=pagination.pages,
		category=category,
	)


@bp.get("/events")
@login_required
def events_list():
	page = max(request.args.get("page", 1, type=int), 1)
	per_page = _coerce_per_page(request.args.get("per_page", 12))
	pagination = Event.query.order_by(Event.date.desc()).paginate(page=page, per_page=per_page, error_out=False)
	return render_template(
		"students/events_list.html",
		events=pagination.items,
		page=pagination.page,
		per_page=pagination.per_page,
		total=pagination.total,
		total_pages=pagination.pages,
	)


@bp.get("/events/<int:event_id>")
@login_required
def event_detail(event_id):
	event = Event.query.get_or_404(event_id)
	images = {}
	if event.images:
		try:
			parsed = json.loads(event.images)
			if isinstance(parsed, dict):
				images = parsed
		except ValueError:
			images = {}
	return render_template("students/event_detail.html", event=event, images=images)


@bp.route("/wall", methods=["GET", "POST"])
@login_required
def wall():
	form = WallMessageForm()

	if form.validate_on_submit():
		author_name = "Anonymous" if form.is_anonymous.data else (current_user.name or "Batch Mate")
		user_id = None if form.is_anonymous.data else current_user.id
		new_message = WallMessage(
			user_id=user_id,
			author_name=author_name,
			message_text=form.message_text.data.strip(),
			is_anonymous=bool(form.is_anonymous.data),
		)
		try:
			db.session.add(new_message)
			db.session.commit()
		except IntegrityError:
			db.session.rollback()
			flash("Message could not be posted. Please try again.", "danger")
			return redirect(url_for("students.wall"))

		flash("Your message has been added to The Wall.", "success")
		return redirect(url_for("students.wall"))

	sort_by = (request.args.get("sort") or "newest").strip().lower()
	author_filter = (request.args.get("author") or "").strip()
	page = max(request.args.get("page", 1, type=int), 1)
	per_page = _coerce_per_page(request.args.get("per_page", 12))

	query = (
		WallMessage.query
		.outerjoin(User, WallMessage.user_id == User.id)
		.outerjoin(Student, User.id == Student.user_id)
		.filter(
			or_(
				WallMessage.is_anonymous.is_(True),
				and_(Student.id.isnot(None), Student.is_deleted.is_(False))
			)
		)
	)
	
	if author_filter:
		# Escape wildcard characters for LIKE clause
		escaped_author = author_filter.replace("%", "\\%").replace("_", "\\_")
		query = query.filter(WallMessage.author_name.ilike(f"%{escaped_author}%", escape="\\"))

	if sort_by == "oldest":
		query = query.order_by(WallMessage.created_at.asc())
	elif sort_by == "author":
		query = query.order_by(WallMessage.author_name.asc(), WallMessage.created_at.desc())
	else:
		sort_by = "newest"
		query = query.order_by(WallMessage.created_at.desc())

	pagination = query.paginate(page=page, per_page=per_page, error_out=False)

	return render_template(
		"students/wall.html",
		form=form,
		messages=pagination.items,
		sort_by=sort_by,
		author_filter=author_filter,
		page=pagination.page,
		total_pages=pagination.pages,
		per_page=pagination.per_page,
		total=pagination.total,
	)
