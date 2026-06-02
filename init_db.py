import os
from pathlib import Path

from app import create_app
from database.db import db

# Ensure model metadata is loaded before create_all runs.
from app.models import Event  # noqa: F401
from app.models import Memory  # noqa: F401
from app.models import Message  # noqa: F401
from app.models import Student  # noqa: F401
from app.models import UpdateRequest  # noqa: F401
from app.models import User  # noqa: F401
from app.models import WallMessage  # noqa: F401


def ensure_upload_dirs(app_root: Path) -> None:
    upload_root = app_root / "app" / "static" / "uploads"
    for child in ["profile_photos", "events", "memories", "temp"]:
        os.makedirs(upload_root / child, exist_ok=True)


def main() -> None:
    app = create_app()
    ensure_upload_dirs(Path(app.root_path).parent)

    with app.app_context():
        pass  # Rely on Alembic migrations instead of db.create_all()

    print("Database tables created and upload folders ensured.")


if __name__ == "__main__":
    main()
