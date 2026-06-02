from app.extensions import db
from flask_login import UserMixin


class User(UserMixin, db.Model):
	__tablename__ = "users"

	id = db.Column(db.Integer, primary_key=True)
	name = db.Column(db.String(120), nullable=False)
	email = db.Column(db.String(255), unique=True, nullable=False)
	password = db.Column(db.String(255), nullable=False)
	role = db.Column(db.String(20), nullable=False)
	is_approved = db.Column(db.Boolean, nullable=False, default=False)
	must_change_password = db.Column(db.Boolean, nullable=False, default=True)
	created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())

	__table_args__ = (
		db.CheckConstraint("role IN ('admin', 'student')", name="ck_users_role"),
	)

	@property
	def is_active(self):
		if not self.is_approved:
			return False
		if self.role == 'student' and self.student and self.student.is_deleted:
			return False
		return True

	student = db.relationship("Student", back_populates="user", uselist=False)
	uploaded_memories = db.relationship("Memory", back_populates="uploader")
	wall_messages = db.relationship("WallMessage", back_populates="user")
	sent_messages = db.relationship(
		"Message", foreign_keys="Message.sender_id", back_populates="sender", lazy="dynamic"
	)
	received_messages = db.relationship(
		"Message", foreign_keys="Message.recipient_id", back_populates="recipient", lazy="dynamic"
	)


class FailedLogin(db.Model):
	__tablename__ = "failed_logins"

	id = db.Column(db.Integer, primary_key=True)
	email = db.Column(db.String(255), unique=True, nullable=False)
	attempts = db.Column(db.Integer, nullable=False, default=0)
	lockout_until = db.Column(db.DateTime(timezone=True), nullable=True)

