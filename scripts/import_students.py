import os
import secrets
import sys
import pandas as pd

# Add the parent directory to sys.path to allow importing from 'app'
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app
from app.extensions import bcrypt, db
from app.models.user import User
from app.models.student import Student
from app.utils.slug import generate_unique_username

def import_students(excel_path):
    app = create_app()
    with app.app_context():
        df = pd.read_excel(excel_path)
        
        # Each student gets a unique random password
        # In production, these should be emailed to each student
        
        added_count = 0
        skipped_count = 0
        
        for index, row in df.iterrows():
            email = str(row['PU mail id']).strip()
            if pd.isna(row['PU mail id']) or not email or email == 'nan':
                continue
                
            name = str(row['Student Name']).strip()
            insta_id = str(row['Insta Id']).strip() if not pd.isna(row['Insta Id']) else None
            linkedin_id = str(row['Linkedin Id']).strip() if not pd.isna(row['Linkedin Id']) else None
            
            if insta_id == 'nan': insta_id = None
            if linkedin_id == 'nan': linkedin_id = None
            
            # check if user exists
            existing_user = User.query.filter_by(email=email).first()
            if existing_user:
                print(f"Skipping {email} - already exists.")
                skipped_count += 1
                continue
                
            # Create User with a unique random password
            random_password = secrets.token_urlsafe(12)
            user = User(
                name=name,
                email=email,
                password=bcrypt.generate_password_hash(random_password).decode("utf-8"),
                role='student',
                is_approved=True,
                must_change_password=True
            )
            db.session.add(user)
            db.session.flush() # to get user.id
            
            # Create Student
            student = Student(
                user_id=user.id,
                username=generate_unique_username(name),
                name=name,
                instagram=insta_id,
                linkedin=linkedin_id
            )
            db.session.add(student)
            
            added_count += 1
            print(f"Added {name} ({email})")
            
        db.session.commit()
        print(f"Import complete! Added {added_count} students. Skipped {skipped_count} students.")

if __name__ == '__main__':
    excel_file = r"c:\Users\sikan\Desktop\batch 2026\Batch2022 (1).xlsx"
    import_students(excel_file)
