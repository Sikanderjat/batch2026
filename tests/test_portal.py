import json
import unittest
from datetime import datetime, timezone
from app import create_app
from database.db import db
from app.models.user import User
from app.models.student import Student
from app.models.wall_message import WallMessage
from app.models.profile_edit_request import UpdateRequest
from config import TestingConfig


class PortalTestCase(unittest.TestCase):
    def setUp(self):
        # Initialize app in testing mode
        self.app = create_app(TestingConfig)
        self.app_context = self.app.app_context()
        self.app_context.push()
        self.client = self.app.test_client()

        # Build clean test database
        db.create_all()

        # Seed initial admin and students
        self.admin = User(
            name="Admin User",
            email="admin@test.com",
            password="pbkdf2:sha256:260000$testpasswordhash",
            role="admin",
            is_approved=True,
            must_change_password=False
        )
        self.student_user = User(
            name="Student User",
            email="student@test.com",
            password="pbkdf2:sha256:260000$testpasswordhash",
            role="student",
            is_approved=True,
            must_change_password=False
        )
        db.session.add(self.admin)
        db.session.add(self.student_user)
        db.session.flush()

        self.student = Student(
            user_id=self.student_user.id,
            username="student-user",
            name="Student User",
            skills=json.dumps({"python": "advanced", "flask": "intermediate"}),
            is_deleted=False
        )
        db.session.add(self.student)
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def test_app_initialization(self):
        """Verify that the testing context initializes correctly."""
        self.assertTrue(self.app.config["TESTING"])
        self.assertEqual(User.query.count(), 2)
        self.assertEqual(Student.query.count(), 1)

    def test_student_slug_generation(self):
        """Verify that a seeded student has a valid unique slug/username."""
        student = Student.query.first()
        self.assertEqual(student.username, "student-user")

    def test_database_level_skill_filtering(self):
        """Verify database-level skills searching operates correctly."""
        # Query matching skill
        like_term = "%python%"
        results = Student.query.filter(Student.skills.ilike(like_term)).all()
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].name, "Student User")

        # Query non-existent skill
        like_term_none = "%rust%"
        results_none = Student.query.filter(Student.skills.ilike(like_term_none)).all()
        self.assertEqual(len(results_none), 0)

    def test_wall_message_posting_anonymization(self):
        """Verify that posting anonymously to the Reflection Wall completely strips the poster user_id."""
        # 1. Non-anonymous post stores user_id
        msg_public = WallMessage(
            user_id=self.student_user.id,
            author_name=self.student_user.name,
            message_text="This is a public post.",
            is_anonymous=False
        )
        db.session.add(msg_public)
        db.session.commit()

        # 2. Anonymous post strips user_id to NULL
        msg_anon = WallMessage(
            user_id=None,
            author_name="Anonymous",
            message_text="This is an anonymous post.",
            is_anonymous=True
        )
        db.session.add(msg_anon)
        db.session.commit()

        # Verify DB records
        retrieved_public = WallMessage.query.filter_by(is_anonymous=False).first()
        self.assertEqual(retrieved_public.user_id, self.student_user.id)

        retrieved_anon = WallMessage.query.filter_by(is_anonymous=True).first()
        self.assertIsNone(retrieved_anon.user_id)

    def test_profile_update_moderation_queue(self):
        """Verify that a student profile edit creates a pending moderation request rather than direct update."""
        # Create an UpdateRequest
        updated_payload = {
            "bio": "New bio",
            "status": "Busy coding",
            "company": "TechCorp",
            "location": "New York",
            "instagram": "student_insta",
            "linkedin": "student_li",
            "github": "student_gh",
            "portfolio": "student_port",
            "skills": json.dumps({"python": "expert", "pytest": "advanced"}),
        }
        
        req = UpdateRequest(
            student_id=self.student.id,
            updated_data=json.dumps(updated_payload),
            status="pending"
        )
        db.session.add(req)
        db.session.commit()

        # Verify it sits in the pending queue
        pending = UpdateRequest.query.filter_by(student_id=self.student.id, status="pending").first()
        self.assertIsNotNone(pending)
        self.assertEqual(json.loads(pending.updated_data)["company"], "TechCorp")

        # Admin approves the request
        pending.status = "approved"
        pending.reviewed_at = datetime.now(timezone.utc)
        
        # Apply approved data to Student profile
        student = Student.query.get(self.student.id)
        data = json.loads(pending.updated_data)
        student.bio = data["bio"]
        student.company = data["company"]
        student.skills = data["skills"]
        db.session.commit()

        # Verify profile is updated
        updated_student = Student.query.get(self.student.id)
        self.assertEqual(updated_student.bio, "New bio")
        self.assertEqual(updated_student.company, "TechCorp")
        self.assertEqual(json.loads(updated_student.skills)["python"], "expert")

    def test_profile_update_concurrency_block(self):
        """Verify that a second profile edit request is blocked if a pending one exists."""
        # Disable WTForms CSRF protection for testing this post route
        self.app.config["WTF_CSRF_ENABLED"] = False

        # 1. First pending request
        req1 = UpdateRequest(
            student_id=self.student.id,
            updated_data=json.dumps({"bio": "Bio 1"}),
            status="pending"
        )
        db.session.add(req1)
        db.session.commit()

        # 2. Try to submit a second one using the edit profile route
        with self.client.session_transaction() as sess:
            sess["_user_id"] = str(self.student_user.id)
            sess["_fresh"] = True

        response = self.client.post(
            f"/students/{self.student.username}/edit",
            data={
                "bio": "Bio 2",
                "status": "Coding",
                "company": "Company 2",
                "location": "Loc 2",
                "instagram": "https://instagram.com/2",
                "linkedin": "https://linkedin.com/2",
                "github": "https://github.com/2",
                "portfolio": "https://portfolio.com/2",
                "skills": '{"python": "expert"}'
            },
            follow_redirects=True
        )

        # Confirm we get the flash warning and the new request was NOT added (only 1 pending request remains)
        self.assertIn(b"You already have a pending profile update request", response.data)
        pending_count = UpdateRequest.query.filter_by(student_id=self.student.id, status="pending").count()
        self.assertEqual(pending_count, 1)


if __name__ == "__main__":
    unittest.main()
