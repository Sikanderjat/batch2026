import os
import sys
import re

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app
from database.db import db
from app.models.student import Student

def slugify(text):
    text = text.lower()
    text = re.sub(r'[^\w\s-]', '', text)
    text = re.sub(r'[\s_-]+', '-', text)
    text = re.sub(r'^-+|-+$', '', text)
    return text

def migrate_slugs():
    app = create_app()
    with app.app_context():
        # First safely add column using direct SQLite execution
        try:
            db.session.execute(db.text("ALTER TABLE students ADD COLUMN username VARCHAR(100)"))
            db.session.commit()
            print("Successfully added username column.")
        except Exception as e:
            db.session.rollback()
            print(f"Column might already exist: {e}")

        # Update slugs
        students = Student.query.all()
        for student in students:
            if not student.name:
                continue
                
            base_slug = slugify(student.name)
            if not base_slug:
                base_slug = f"student-{student.id}"
                
            slug = base_slug
            counter = 1
            
            while True:
                # Check uniqueness, ignoring current student
                existing = Student.query.filter(Student.username == slug, Student.id != student.id).first()
                if not existing:
                    break
                slug = f"{base_slug}-{counter}"
                counter += 1
                
            student.username = slug
            print(f"Assigned slug '{slug}' to '{student.name}'")
            
        db.session.commit()
        print("Completed slug migration.")

if __name__ == '__main__':
    migrate_slugs()
