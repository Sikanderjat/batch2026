from app.extensions import db


class WallMessage(db.Model):
    __tablename__ = "wall_messages"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    author_name = db.Column(db.String(120), nullable=False)
    message_text = db.Column(db.Text, nullable=False)
    is_anonymous = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())

    __table_args__ = (
        db.Index("idx_wall_messages_created_at", "created_at"),
    )

    user = db.relationship("User", back_populates="wall_messages")
