import json
import os
import secrets
from datetime import timezone

from flask import current_app, abort
from flask import flash
from flask import redirect
from flask import render_template
from flask_login import current_user
from flask import request
from flask import url_for
from sqlalchemy.exc import IntegrityError

from app.blueprints.admin import bp
from app.blueprints.admin.forms import AdminStudentForm
from app.blueprints.admin.forms import EventForm
from app.blueprints.admin.forms import MemoryForm
from app.extensions import bcrypt
from app.models.event import Event
from app.models.memory import Memory
from app.models.student import Student
from app.models.user import User
from app.models.wall_message import WallMessage
from app.models.profile_edit_request import UpdateRequest
from app.security.decorators import admin_required
from app.utils.slug import generate_unique_username
from app.security.upload_security import UploadValidationError
from app.security.upload_security import save_validated_upload
from app.utils.url import sanitize_url
from database.db import db


ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp", "gif"}
ALLOWED_IMAGE_MIME_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}


def _upload_root(subfolder):
	return os.path.abspath(os.path.join(bp.root_path, "..", "..", "static", "uploads", subfolder))


def _safe_remove_relative_path(relative_path, upload_root):
	if not relative_path:
		return

	resolved_path = os.path.abspath(os.path.join(upload_root, relative_path))
	resolved_root = os.path.abspath(upload_root)
	if os.path.commonpath([resolved_path, resolved_root]) != resolved_root:
		return

	if os.path.exists(resolved_path):
		os.remove(resolved_path)





@bp.get("/")
@admin_required
def dashboard():
	total_active_students = Student.query.filter_by(is_deleted=False).count()
	return render_template(
		"admin/dashboard.html",
		total_active_students=total_active_students,
	)


@bp.get("/students")
@admin_required
def manage_students():
	page = request.args.get("page", 1, type=int)
	pagination = Student.query.filter_by(is_deleted=False).order_by(Student.id.asc()).paginate(page=page, per_page=10, error_out=False)
	return render_template("admin/manage_students.html", students=pagination.items, pagination=pagination)


@bp.route("/students/new", methods=["GET", "POST"])
@admin_required
def create_student():
	form = AdminStudentForm()
	if form.validate_on_submit():
		normalized_email = form.email.data.strip().lower()

		existing = User.query.filter_by(email=normalized_email).first()
		if existing:
			flash("A user with this email already exists.", "danger")
			return render_template("admin/student_form.html", form=form, mode="create", student=None)

		try:
			skills_dict = json.loads(form.skills.data or "{}")
		except ValueError:
			flash("Skills must be valid JSON.", "danger")
			return render_template("admin/student_form.html", form=form, mode="create", student=None)

		if not isinstance(skills_dict, dict):
			flash("Skills JSON must be an object/dictionary.", "danger")
			return render_template("admin/student_form.html", form=form, mode="create", student=None)

		default_password = secrets.token_urlsafe(12)
		user = User(
			name=form.name.data.strip(),
			email=normalized_email,
			password=bcrypt.generate_password_hash(default_password).decode("utf-8"),
			role="student",
			is_approved=True,
			must_change_password=True,
		)
		student = Student(
			user=user,
			username=generate_unique_username(form.name.data.strip()),
			name=form.name.data.strip(),
			bio=(form.bio.data or "").strip() or None,
			company=(form.company.data or "").strip() or None,
			location=(form.location.data or "").strip() or None,
			skills=json.dumps(skills_dict, ensure_ascii=True),
			instagram=sanitize_url(form.instagram.data),
			linkedin=sanitize_url(form.linkedin.data),
			github=sanitize_url(form.github.data),
			portfolio=sanitize_url(form.portfolio.data),
		)

		upload = request.files.get("photo")
		saved_name = None
		if upload and upload.filename:
			try:
				saved_name = save_validated_upload(
					upload,
					_upload_root("profile_photos"),
					ALLOWED_IMAGE_EXTENSIONS,
					ALLOWED_IMAGE_MIME_TYPES,
				)
				student.photo = saved_name
			except UploadValidationError as exc:
				current_app.logger.error(f"Operation failed: {exc}")
				flash("An error occurred while processing your request.", "danger")
				return render_template("admin/student_form.html", form=form, mode="create", student=None)

		try:
			db.session.add(user)
			db.session.add(student)
			db.session.commit()
		except IntegrityError:
			db.session.rollback()
			if saved_name:
				_safe_remove_relative_path(saved_name, _upload_root("profile_photos"))
			flash("Could not create student due to a database constraint.", "danger")
			return render_template("admin/student_form.html", form=form, mode="create", student=None)

		flash(f"Student account created. Temporary password: {default_password}", "success")
		return redirect(url_for("admin.manage_students"))

	return render_template("admin/student_form.html", form=form, mode="create", student=None)


@bp.route("/students/<int:student_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_student(student_id):
	student = Student.query.get_or_404(student_id)
	if student.is_deleted:
		abort(403)

	form = AdminStudentForm()
	if request.method == "GET":
		form.name.data = student.name or ""
		form.email.data = student.user.email if student.user else ""
		form.bio.data = student.bio or ""
		form.company.data = student.company or ""
		form.location.data = student.location or ""
		form.instagram.data = student.instagram or ""
		form.linkedin.data = student.linkedin or ""
		form.github.data = student.github or ""
		form.portfolio.data = student.portfolio or ""
		form.skills.data = student.skills or "{}"

	if form.validate_on_submit():
		try:
			skills_dict = json.loads(form.skills.data or "{}")
		except ValueError:
			flash("Skills must be valid JSON.", "danger")
			return render_template("admin/student_form.html", form=form, mode="edit", student=student)

		if not isinstance(skills_dict, dict):
			flash("Skills JSON must be an object/dictionary.", "danger")
			return render_template("admin/student_form.html", form=form, mode="edit", student=student)

		normalized_email = form.email.data.strip().lower()
		email_owner = User.query.filter(User.email == normalized_email, User.id != student.user_id).first()
		if email_owner:
			flash("Email already in use by another account.", "danger")
			return render_template("admin/student_form.html", form=form, mode="edit", student=student)

		student.name = form.name.data.strip()
		if student.user:
			student.user.name = form.name.data.strip()
			student.user.email = normalized_email

		student.bio = (form.bio.data or "").strip() or None
		student.company = (form.company.data or "").strip() or None
		student.location = (form.location.data or "").strip() or None
		student.skills = json.dumps(skills_dict, ensure_ascii=True)
		student.instagram = sanitize_url(form.instagram.data)
		student.linkedin = sanitize_url(form.linkedin.data)
		student.github = sanitize_url(form.github.data)
		student.portfolio = sanitize_url(form.portfolio.data)

		upload = request.files.get("photo")
		saved_name = None
		old_photo = None
		if upload and upload.filename:
			try:
				saved_name = save_validated_upload(
					upload,
					_upload_root("profile_photos"),
					ALLOWED_IMAGE_EXTENSIONS,
					ALLOWED_IMAGE_MIME_TYPES,
				)
				if student.photo:
					old_photo = student.photo
				student.photo = saved_name
			except UploadValidationError as exc:
				current_app.logger.error(f"Operation failed: {exc}")
				flash("An error occurred while processing your request.", "danger")
				return render_template("admin/student_form.html", form=form, mode="edit", student=student)

		try:
			db.session.commit()
			if old_photo:
				_safe_remove_relative_path(old_photo, _upload_root("profile_photos"))
		except IntegrityError:
			db.session.rollback()
			if saved_name:
				_safe_remove_relative_path(saved_name, _upload_root("profile_photos"))
			flash("Could not update student due to a database constraint.", "danger")
			return render_template("admin/student_form.html", form=form, mode="edit", student=student)

		flash("Student updated.", "success")
		return redirect(url_for("admin.manage_students"))

	return render_template("admin/student_form.html", form=form, mode="edit", student=student)


@bp.post("/students/<int:student_id>/delete-photo")
@admin_required
def delete_student_photo(student_id):
	student = Student.query.get_or_404(student_id)
	if student.is_deleted:
		abort(403)
		
	old_photo = student.photo
	if old_photo:
		student.photo = None
		try:
			db.session.commit()
			_safe_remove_relative_path(old_photo, _upload_root("profile_photos"))
			flash("Profile photo removed.", "success")
		except IntegrityError:
			db.session.rollback()
			flash("Could not remove photo. Please try again.", "danger")
	else:
		flash("No photo to remove.", "info")

	return redirect(url_for("admin.edit_student", student_id=student.id))


@bp.post("/students/<int:student_id>/delete")
@admin_required
def delete_student(student_id):
	student = Student.query.get_or_404(student_id)
	target_user = student.user

	if target_user and target_user.id == current_user.id:
		abort(403)

	student.is_deleted = True
	if target_user:
		target_user.is_approved = False

	try:
		db.session.commit()
	except IntegrityError:
		db.session.rollback()
		flash("Failed to delete student due to a database constraint.", "danger")
		return redirect(url_for("admin.manage_students"))

	flash("Student soft-deleted.", "info")
	return redirect(url_for("admin.manage_students"))




@bp.route("/events", methods=["GET", "POST"])
@admin_required
def manage_events():
	form = EventForm()
	page = request.args.get("page", 1, type=int)

	if form.validate_on_submit():
		images_payload = {}
		raw_images = (form.images.data or "").strip()
		if raw_images:
			try:
				parsed_images = json.loads(raw_images)
			except ValueError:
				flash("Images must be valid JSON.", "danger")
				pagination = Event.query.order_by(Event.date.desc()).paginate(page=page, per_page=10, error_out=False)
				return render_template("admin/events.html", form=form, events=pagination.items, pagination=pagination)
			if not isinstance(parsed_images, dict):
				flash("Images JSON must be an object/dictionary.", "danger")
				pagination = Event.query.order_by(Event.date.desc()).paginate(page=page, per_page=10, error_out=False)
				return render_template("admin/events.html", form=form, events=pagination.items, pagination=pagination)
			images_payload = parsed_images

		upload = request.files.get("event_image")
		saved_name = None
		if upload and upload.filename:
			try:
				saved_name = save_validated_upload(
					upload,
					_upload_root("events"),
					ALLOWED_IMAGE_EXTENSIONS,
					ALLOWED_IMAGE_MIME_TYPES,
				)
			except UploadValidationError as exc:
				current_app.logger.error(f"Operation failed: {exc}")
				flash("An error occurred while processing your request.", "danger")
				pagination = Event.query.order_by(Event.date.desc()).paginate(page=page, per_page=10, error_out=False)
				return render_template("admin/events.html", form=form, events=pagination.items, pagination=pagination)

			images_payload.setdefault("files", [])
			images_payload["files"].append(saved_name)

		event = Event(
			title=form.title.data.strip(),
			description=(form.description.data or "").strip() or None,
			date=form.date.data.replace(tzinfo=timezone.utc),
			location=(form.location.data or "").strip() or None,
			images=json.dumps(images_payload, ensure_ascii=True),
		)

		try:
			db.session.add(event)
			db.session.commit()
		except IntegrityError:
			db.session.rollback()
			if saved_name:
				_safe_remove_relative_path(saved_name, _upload_root("events"))
			flash("Failed to save event due to a database constraint.", "danger")
			pagination = Event.query.order_by(Event.date.desc()).paginate(page=page, per_page=10, error_out=False)
			return render_template("admin/events.html", form=form, events=pagination.items, pagination=pagination)

		flash("Event created.", "success")
		return redirect(url_for("admin.manage_events"))

	pagination = Event.query.order_by(Event.date.desc()).paginate(page=page, per_page=10, error_out=False)
	return render_template("admin/events.html", form=form, events=pagination.items, pagination=pagination)


@bp.route("/events/<int:event_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_event(event_id):
	event = Event.query.get_or_404(event_id)
	form = EventForm()

	if request.method == "GET":
		form.title.data = event.title or ""
		form.description.data = event.description or ""
		form.location.data = event.location or ""
		if event.date:
			form.date.data = event.date.replace(tzinfo=None)
		form.images.data = event.images or "{}"

	if form.validate_on_submit():
		existing_images = {}
		if event.images:
			try:
				parsed_existing_images = json.loads(event.images)
				if isinstance(parsed_existing_images, dict):
					existing_images = parsed_existing_images
			except ValueError:
				existing_images = {}

		try:
			parsed_images = json.loads(form.images.data or "{}")
		except ValueError:
			flash("Images must be valid JSON.", "danger")
			return render_template("admin/event_form.html", form=form, event=event)

		if not isinstance(parsed_images, dict):
			flash("Images JSON must be an object/dictionary.", "danger")
			return render_template("admin/event_form.html", form=form, event=event)

		upload = request.files.get("event_image")
		saved_name = None
		if upload and upload.filename:
			try:
				saved_name = save_validated_upload(
					upload,
					_upload_root("events"),
					ALLOWED_IMAGE_EXTENSIONS,
					ALLOWED_IMAGE_MIME_TYPES,
				)
			except UploadValidationError as exc:
				current_app.logger.error(f"Operation failed: {exc}")
				flash("An error occurred while processing your request.", "danger")
				return render_template("admin/event_form.html", form=form, event=event)

			merged_files = parsed_images.get("files")
			if not isinstance(merged_files, list):
				merged_files = []
			merged_files.append(saved_name)
			parsed_images["files"] = merged_files
		elif "files" not in parsed_images and isinstance(existing_images.get("files"), list):
			parsed_images["files"] = existing_images["files"]

		event.title = form.title.data.strip()
		event.description = (form.description.data or "").strip() or None
		event.location = (form.location.data or "").strip() or None
		event.date = form.date.data.replace(tzinfo=timezone.utc)
		event.images = json.dumps(parsed_images, ensure_ascii=True)

		try:
			db.session.commit()
		except IntegrityError:
			db.session.rollback()
			if saved_name:
				_safe_remove_relative_path(saved_name, _upload_root("events"))
			flash("Failed to update event due to a database constraint.", "danger")
			return render_template("admin/event_form.html", form=form, event=event)

		flash("Event updated.", "success")
		return redirect(url_for("admin.manage_events"))

	return render_template("admin/event_form.html", form=form, event=event)


@bp.post("/events/<int:event_id>/delete")
@admin_required
def delete_event(event_id):
	event = Event.query.get_or_404(event_id)
	images_payload = {}
	if event.images:
		try:
			parsed_images = json.loads(event.images)
			if isinstance(parsed_images, dict):
				images_payload = parsed_images
		except ValueError:
			images_payload = {}

	upload_root = _upload_root("events")

	try:
		db.session.delete(event)
		db.session.commit()
		for image_name in images_payload.get("files", []):
			if isinstance(image_name, str):
				_safe_remove_relative_path(image_name, upload_root)
	except IntegrityError:
		db.session.rollback()
		flash("Failed to delete event due to a database constraint.", "danger")
		return redirect(url_for("admin.manage_events"))

	flash("Event deleted.", "info")
	return redirect(url_for("admin.manage_events"))


@bp.route("/memories", methods=["GET", "POST"])
@admin_required
def manage_memories():
	form = MemoryForm()
	page = request.args.get("page", 1, type=int)

	if form.validate_on_submit():
		upload = request.files.get("image")
		if not upload or not upload.filename:
			flash("Memory image is required.", "danger")
			pagination = Memory.query.order_by(Memory.created_at.desc()).paginate(page=page, per_page=10, error_out=False)
			return render_template("admin/memories.html", form=form, memories=pagination.items, pagination=pagination)

		try:
			saved_name = save_validated_upload(
				upload,
				_upload_root("memories"),
				ALLOWED_IMAGE_EXTENSIONS,
				ALLOWED_IMAGE_MIME_TYPES,
			)
		except UploadValidationError as exc:
			current_app.logger.error(f"Operation failed: {exc}")
			flash("An error occurred while processing your request.", "danger")
			pagination = Memory.query.order_by(Memory.created_at.desc()).paginate(page=page, per_page=10, error_out=False)
			return render_template("admin/memories.html", form=form, memories=pagination.items, pagination=pagination)

		memory = Memory(
			image_path=saved_name,
			category=(form.category.data or "").strip() or None,
			caption=(form.caption.data or "").strip() or None,
			uploaded_by=current_user.id,
		)

		try:
			db.session.add(memory)
			db.session.commit()
		except IntegrityError:
			db.session.rollback()
			if saved_name:
				_safe_remove_relative_path(saved_name, _upload_root("memories"))
			flash("Failed to save memory due to a database constraint.", "danger")
			pagination = Memory.query.order_by(Memory.created_at.desc()).paginate(page=page, per_page=10, error_out=False)
			return render_template("admin/memories.html", form=form, memories=pagination.items, pagination=pagination)

		flash("Memory created.", "success")
		return redirect(url_for("admin.manage_memories"))

	pagination = Memory.query.order_by(Memory.created_at.desc()).paginate(page=page, per_page=10, error_out=False)
	return render_template("admin/memories.html", form=form, memories=pagination.items, pagination=pagination)


@bp.route("/memories/<int:memory_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_memory(memory_id):
	memory = Memory.query.get_or_404(memory_id)
	form = MemoryForm()

	if request.method == "GET":
		form.image_path.data = memory.image_path or ""
		form.category.data = memory.category or ""
		form.caption.data = memory.caption or ""

	if form.validate_on_submit():
		upload = request.files.get("image")
		saved_name = None
		old_path = memory.image_path

		if upload and upload.filename:
			try:
				saved_name = save_validated_upload(
					upload,
					_upload_root("memories"),
					ALLOWED_IMAGE_EXTENSIONS,
					ALLOWED_IMAGE_MIME_TYPES,
				)
			except UploadValidationError as exc:
				current_app.logger.error(f"Operation failed: {exc}")
				flash("An error occurred while processing your request.", "danger")
				return render_template("admin/memory_form.html", form=form, memory=memory)

			memory.image_path = saved_name
		elif form.image_path.data:
			memory.image_path = form.image_path.data.strip()

		memory.category = (form.category.data or "").strip() or None
		memory.caption = (form.caption.data or "").strip() or None

		try:
			db.session.commit()
			if saved_name and old_path:
				_safe_remove_relative_path(old_path, _upload_root("memories"))
		except IntegrityError:
			db.session.rollback()
			if saved_name:
				_safe_remove_relative_path(saved_name, _upload_root("memories"))
			flash("Failed to update memory due to a database constraint.", "danger")
			return render_template("admin/memory_form.html", form=form, memory=memory)

		flash("Memory updated.", "success")
		return redirect(url_for("admin.manage_memories"))

	return render_template("admin/memory_form.html", form=form, memory=memory)


@bp.post("/memories/<int:memory_id>/delete")
@admin_required
def delete_memory(memory_id):
	memory = Memory.query.get_or_404(memory_id)
	image_path = memory.image_path
	try:
		db.session.delete(memory)
		db.session.commit()
		if image_path:
			_safe_remove_relative_path(image_path, _upload_root("memories"))
	except IntegrityError:
		db.session.rollback()
		flash("Failed to delete memory due to a database constraint.", "danger")
		return redirect(url_for("admin.manage_memories"))

	flash("Memory deleted.", "info")
	return redirect(url_for("admin.manage_memories"))


@bp.post("/wall_messages/<int:message_id>/delete")
@admin_required
def delete_wall_message(message_id):
	message = WallMessage.query.get_or_404(message_id)
	try:
		db.session.delete(message)
		db.session.commit()
		flash("Wall message deleted.", "info")
	except IntegrityError:
		db.session.rollback()
		flash("Failed to delete wall message due to a database constraint.", "danger")
	return redirect(url_for("students.wall"))


@bp.get("/chat-monitoring")
@admin_required
def chat_monitoring():
	from sqlalchemy.orm import joinedload
	students = Student.query.options(joinedload(Student.user)).filter_by(is_deleted=False).order_by(Student.name.asc()).all()
	return render_template("admin/monitoring.html", students=students)


@bp.get("/api/chat/users")
@admin_required
def api_chat_users():
	from flask import jsonify

	students = Student.query.filter_by(is_deleted=False).order_by(Student.name.asc()).all()
	return jsonify({
		"users": [
			{
				"id": s.user_id,
				"name": s.name,
				"photo": s.photo,
			}
			for s in students
		]
	})


@bp.get("/profile-edits")
@admin_required
def review_profile_edits():
	from sqlalchemy.orm import joinedload
	pending_requests = UpdateRequest.query.options(joinedload(UpdateRequest.student)).filter_by(status="pending").order_by(UpdateRequest.requested_at.desc()).all()
	return render_template("admin/review_profile_edits.html", pending_requests=pending_requests)


@bp.post("/profile-edits/<int:request_id>/<string:decision>")
@admin_required
def process_profile_edit_request(request_id, decision):
	if decision not in ("approve", "reject"):
		abort(400)

	req = UpdateRequest.query.get_or_404(request_id)
	if req.status != "pending":
		flash("This request has already been reviewed.", "warning")
		return redirect(url_for("admin.review_profile_edits"))

	from datetime import datetime, timezone
	req.status = "approved" if decision == "approve" else "rejected"
	req.reviewed_at = datetime.now(timezone.utc)

	if decision == "approve":
		student = req.student
		try:
			data = json.loads(req.updated_data)
			# Apply fields
			student.bio = data.get("bio")
			student.status = data.get("status")
			student.company = data.get("company")
			student.location = data.get("location")
			student.instagram = data.get("instagram")
			student.linkedin = data.get("linkedin")
			student.github = data.get("github")
			student.portfolio = data.get("portfolio")
			student.skills = data.get("skills")

			old_photo = None
			if data.get("photo"):
				old_photo = student.photo
				student.photo = data["photo"]

			db.session.commit()
			if old_photo:
				_safe_remove_relative_path(old_photo, _upload_root("profile_photos"))
			flash(f"Profile update approved for student {student.name}.", "success")
		except Exception as e:
			db.session.rollback()
			flash(f"Error approving profile edit: {e}", "danger")
	else:
		# Rejected: clean up new uploaded photo since it won't be used
		try:
			data = json.loads(req.updated_data)
			if data.get("photo"):
				_safe_remove_relative_path(data["photo"], _upload_root("profile_photos"))
		except Exception:
			pass
		try:
			db.session.commit()
			flash("Profile update rejected.", "info")
		except Exception as e:
			db.session.rollback()
			flash(f"Error rejecting profile edit: {e}", "danger")

	return redirect(url_for("admin.review_profile_edits"))

