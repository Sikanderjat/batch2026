from app.extensions import db


class Message(db.Model):
    __tablename__ = "messages"

    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    recipient_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    room_id = db.Column(db.String(100), nullable=True)
    content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(
        db.DateTime(timezone=True), nullable=False, server_default=db.func.now()
    )
    is_deleted = db.Column(db.Boolean, nullable=False, default=False)

    __table_args__ = (
        db.Index("ix_messages_room_id", "room_id"),
        db.Index("ix_messages_sender_id", "sender_id"),
        db.Index("ix_messages_recipient_id", "recipient_id"),
        db.Index("ix_messages_timestamp", "timestamp"),
    )

    sender = db.relationship(
        "User", foreign_keys=[sender_id], back_populates="sent_messages"
    )
    recipient = db.relationship(
        "User", foreign_keys=[recipient_id], back_populates="received_messages"
    )

    def to_dict(self):
        return {
            "id": self.id,
            "sender_id": self.sender_id,
            "sender_name": self.sender.name if self.sender else "Unknown",
            "recipient_id": self.recipient_id,
            "room_id": self.room_id,
            "content": self.content,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "is_deleted": self.is_deleted,
        }
