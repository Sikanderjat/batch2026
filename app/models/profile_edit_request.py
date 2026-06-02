from app.extensions import db


class UpdateRequest(db.Model):
	__tablename__ = "update_requests"

	id = db.Column(db.Integer, primary_key=True)
	student_id = db.Column(db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False)
	updated_data = db.Column(db.Text, nullable=False)
	status = db.Column(db.String(20), nullable=False, default="pending")
	requested_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())
	reviewed_at = db.Column(db.DateTime(timezone=True), nullable=True)

	__table_args__ = (
		db.CheckConstraint("status IN ('pending', 'approved', 'rejected')", name="ck_update_requests_status"),
		db.Index(
			"uix_pending_update_request",
			"student_id",
			unique=True,
			sqlite_where=db.text("status = 'pending'"),
			postgresql_where=db.text("status = 'pending'"),
		),
	)

	student = db.relationship("Student", back_populates="update_requests")
