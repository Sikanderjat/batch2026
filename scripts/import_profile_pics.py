"""
Import Downloaded Profile Pictures into the App
================================================
Copies images from `profile_pics/` into `app/static/uploads/profile_photos/`
and updates the corresponding Student.photo column in the database.

Usage:
    python scripts/import_profile_pics.py
    python scripts/import_profile_pics.py --dry-run   # Preview without changes
"""

import os
import re
import sys
import shutil
import argparse
from pathlib import Path

# Allow imports from project root
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from app import create_app
from app.models.student import Student
from database.db import db


# --- Configuration -----------------------------------------------------------

PROFILE_PICS_DIR = BASE_DIR / "profile_pics"
UPLOAD_DIR = BASE_DIR / "app" / "static" / "uploads" / "profile_photos"

# Image extensions to process
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


# --- Helpers -----------------------------------------------------------------

def normalize_name(name: str) -> str:
    """Normalize a name for comparison: lowercase, strip, collapse whitespace."""
    name = name.strip().lower()
    name = re.sub(r"[^a-z0-9\s]", "", name)
    name = re.sub(r"\s+", " ", name)
    return name


def parse_filename(filename: str) -> tuple[str | None, str | None]:
    """Parse a profile pic filename like '23_sikander.jpg' -> (sno='23', name='sikander')."""
    stem = Path(filename).stem  # e.g. '23_sikander'
    match = re.match(r"^(\d+|[a-zA-Z])_(.+)$", stem)
    if not match:
        return None, None
    sno = match.group(1)
    name = match.group(2).replace("_", " ")
    return sno, name


def find_student_by_id(students_by_id: dict, sno: str) -> Student | None:
    """Try to find a student by ID."""
    try:
        student_id = int(sno)
    except (TypeError, ValueError):
        return None
    return students_by_id.get(student_id)


def find_student_by_name(students_by_name: dict, name: str) -> Student | None:
    """Try to find a student by normalized name."""
    normalized = normalize_name(name)
    return students_by_name.get(normalized)


# --- Main --------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Import profile pics into the app")
    parser.add_argument("--dry-run", action="store_true", help="Preview without copying files or updating DB")
    args = parser.parse_args()

    print("=" * 60)
    print("  Profile Picture Import Script")
    print("=" * 60)
    print(f"\n  Source:      {PROFILE_PICS_DIR}")
    print(f"  Destination: {UPLOAD_DIR}")
    print(f"  Dry run:     {args.dry_run}")

    # Collect image files
    if not PROFILE_PICS_DIR.exists():
        print(f"\n  [ERROR] Source directory not found: {PROFILE_PICS_DIR}")
        sys.exit(1)

    image_files = sorted([
        f for f in PROFILE_PICS_DIR.iterdir()
        if f.is_file() and f.suffix.lower() in IMAGE_EXTENSIONS and not f.name.startswith("_")
    ])

    print(f"\n  Found {len(image_files)} image files to process")

    if not image_files:
        print("  Nothing to import.")
        return

    # Ensure destination directory exists
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    # Boot Flask app for DB access
    app = create_app()

    with app.app_context():
        all_students = Student.query.filter_by(is_deleted=False).all()
        print(f"  Found {len(all_students)} active students in DB")

        # Build lookup indices
        students_by_id = {s.id: s for s in all_students}
        students_by_name = {normalize_name(s.name): s for s in all_students}

        matched = 0
        skipped = 0
        failed = 0
        already_has_photo = 0

        for img_file in image_files:
            sno, name = parse_filename(img_file.name)
            if sno is None:
                print(f"\n  [SKIP] Could not parse filename: {img_file.name}")
                skipped += 1
                continue

            # Match by name (ID matching is unreliable — Excel sno ≠ DB Student.id)
            student = find_student_by_name(students_by_name, name)
            match_method = "name"

            if student is None:
                print(f"\n  [MISS] No student match for: {img_file.name} (sno={sno}, name={name})")
                failed += 1
                continue

            # Check if student already has a photo set
            if student.photo:
                # Check if the photo file actually exists
                existing_photo_path = UPLOAD_DIR / student.photo
                if existing_photo_path.exists():
                    print(f"\n  [KEEP] {student.name} (ID={student.id}) already has photo: {student.photo}")
                    already_has_photo += 1
                    continue

            # Copy file to uploads directory
            dest_path = UPLOAD_DIR / img_file.name
            print(f"\n  [MATCH] {img_file.name} -> {student.name} (ID={student.id}, by {match_method})")

            if not args.dry_run:
                shutil.copy2(str(img_file), str(dest_path))
                student.photo = img_file.name
                print(f"    Copied and set photo = {img_file.name}")

            matched += 1

        # Commit all changes
        if not args.dry_run and matched > 0:
            try:
                db.session.commit()
                print(f"\n  [OK] Database committed successfully")
            except Exception as e:
                db.session.rollback()
                print(f"\n  [ERROR] Database commit failed: {e}")
                sys.exit(1)

        # Summary
        print("\n" + "=" * 60)
        print("  IMPORT SUMMARY")
        print("=" * 60)
        print(f"  Matched & imported:  {matched}")
        print(f"  Already has photo:   {already_has_photo}")
        print(f"  No student match:    {failed}")
        print(f"  Unparseable files:   {skipped}")
        print(f"  Total processed:     {len(image_files)}")

        if args.dry_run:
            print("\n  ** DRY RUN — no files copied, no DB changes made **")


if __name__ == "__main__":
    main()
