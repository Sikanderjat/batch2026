import os
import uuid

try:
	import magic
except Exception:  # pragma: no cover - platform-specific native dependency failure
	magic = None
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename


class UploadValidationError(ValueError):
	pass


def save_validated_upload(file_obj: FileStorage, upload_root: str, allowed_extensions, allowed_mime_types):
	if file_obj is None or not file_obj.filename:
		raise UploadValidationError("No file uploaded.")

	safe_name = secure_filename(file_obj.filename)
	if not safe_name:
		raise UploadValidationError("Invalid filename.")

	_, ext = os.path.splitext(safe_name)
	extension = ext.lower().lstrip(".")
	if extension not in allowed_extensions:
		raise UploadValidationError("File extension is not allowed.")

	if magic is None:
		raise UploadValidationError(
			"python-magic backend unavailable. Install libmagic (Linux) or python-magic-bin (Windows)."
		)

	# Validate MIME from real bytes, not extension.
	sniff = file_obj.stream.read(4096)
	file_obj.stream.seek(0)
	detected_mime = magic.from_buffer(sniff, mime=True)
	if detected_mime not in allowed_mime_types:
		raise UploadValidationError("File MIME type is not allowed.")

	os.makedirs(upload_root, exist_ok=True)
	candidate_name = f"{uuid.uuid4().hex}_{safe_name}"
	destination = os.path.abspath(os.path.join(upload_root, candidate_name))
	root = os.path.abspath(upload_root)

	if os.path.commonpath([destination, root]) != root:
		raise UploadValidationError("Unsafe upload destination.")

	file_obj.save(destination)
	return candidate_name
