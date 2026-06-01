import json
import secrets

from app import create_app
from app.extensions import bcrypt
from app.models.student import Student
from app.models.user import User
from app.utils.slug import generate_unique_username
from database.db import db


def _normalized_email(value: str) -> str:
    return value.strip().lower()


def seed_admin() -> None:
    admin_email = _normalized_email("admin@batch2026.edu")
    existing = User.query.filter_by(email=admin_email).first()
    if existing:
        return

    admin_password = secrets.token_urlsafe(16)
    admin = User(
        name="Batch Admin",
        email=admin_email,
        password=bcrypt.generate_password_hash(admin_password).decode("utf-8"),
        role="admin",
        is_approved=True,
        must_change_password=True,
    )
    db.session.add(admin)
    print(f"Admin account created — email: {admin_email}, password: {admin_password}")


def seed_students() -> None:
    sample_students = [
        {
            "name": "Aarav Patel",
            "email": "aarav.patel@batch2026.edu",
            "company": "Acme Labs",
            "location": "Pune",
            "skills": {"python": "advanced", "flask": "advanced", "sql": "intermediate"},
        },
        {
            "name": "Meera Shah",
            "email": "meera.shah@batch2026.edu",
            "company": "ByteForge",
            "location": "Bengaluru",
            "skills": {"frontend": "advanced", "tailwind": "advanced", "ux": "intermediate"},
        },
        {
            "name": "Rohan Iyer",
            "email": "rohan.iyer@batch2026.edu",
            "company": "CloudNest",
            "location": "Hyderabad",
            "skills": {"devops": "intermediate", "docker": "advanced", "postgres": "intermediate"},
        },
    ]

    for entry in sample_students:
        email = _normalized_email(entry["email"])
        if User.query.filter_by(email=email).first():
            continue

        user = User(
            name=entry["name"],
            email=email,
            password=bcrypt.generate_password_hash(secrets.token_urlsafe(12)).decode("utf-8"),
            role="student",
            is_approved=True,
            must_change_password=True,
        )

        student = Student(
            user=user,
            username=generate_unique_username(entry["name"]),
            name=entry["name"],
            company=entry["company"],
            location=entry["location"],
            skills=json.dumps(entry["skills"], ensure_ascii=True),
            bio=f"Hello, I am {entry['name']} from Batch 2022-2026.",
            is_deleted=False,
        )

        db.session.add(user)
        db.session.add(student)


def main() -> None:
    app = create_app()
    with app.app_context():
        seed_admin()
        seed_students()
        db.session.commit()

    print("Seed data inserted successfully.")


if __name__ == "__main__":
    main()
