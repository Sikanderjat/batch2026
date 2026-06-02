from app.extensions import db


class Student(db.Model):
    __tablename__ = "students"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    username = db.Column(db.String(100), unique=True, nullable=True)
    name = db.Column(db.String(120), nullable=False)
    photo = db.Column(db.String(255), nullable=True)
    bio = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(100), nullable=True)
    company = db.Column(db.String(150), nullable=True)
    location = db.Column(db.String(150), nullable=True)
    skills = db.Column(db.Text, nullable=True)
    instagram = db.Column(db.String(255), nullable=True)
    linkedin = db.Column(db.String(255), nullable=True)
    github = db.Column(db.String(255), nullable=True)
    portfolio = db.Column(db.String(255), nullable=True)
    is_deleted = db.Column(db.Boolean, nullable=False, default=False)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now(), onupdate=db.func.now())

    __table_args__ = (
        db.Index("ix_students_name", "name"),
        db.Index("ix_students_company", "company"),
    )

    user = db.relationship("User", back_populates="student")
    update_requests = db.relationship("UpdateRequest", back_populates="student")
