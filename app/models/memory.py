from app.extensions import db


class Memory(db.Model):
    __tablename__ = "memories"

    id = db.Column(db.Integer, primary_key=True)
    image_path = db.Column(db.String(255), nullable=False)
    category = db.Column(db.String(100), nullable=True)
    caption = db.Column(db.Text, nullable=True)
    uploaded_by = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())

    __table_args__ = (
        db.Index("idx_memories_category", "category"),
        db.Index("idx_memories_created_at", "created_at"),
    )

    uploader = db.relationship("User", back_populates="uploaded_memories")
