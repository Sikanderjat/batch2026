from flask import jsonify, render_template, request
from flask_login import current_user, login_required
from sqlalchemy import or_, and_

from app.blueprints.chat import bp
from app.models.message import Message
from app.models.student import Student
from app.models.user import User
from database.db import db


def _get_dm_room(user_id_1, user_id_2):
    """Derive a deterministic private room name from two user IDs."""
    low, high = sorted([int(user_id_1), int(user_id_2)])
    return f"dm_{low}_{high}"


@bp.get("/")
@login_required
def chat_index():
    """Render chat UI showing global room by default."""
    students = (
        Student.query
        .filter_by(is_deleted=False)
        .join(User, Student.user_id == User.id)
        .filter(User.id != current_user.id)
        .order_by(Student.name.asc())
        .all()
    )
    return render_template(
        "chat/chat.html",
        dm_target=None,
        students=students,
    )


@bp.get("/dm/<int:user_id>")
@login_required
def chat_dm(user_id):
    """Render chat UI with a specific DM pre-selected."""
    target_user = User.query.get_or_404(user_id)
    students = (
        Student.query
        .filter_by(is_deleted=False)
        .join(User, Student.user_id == User.id)
        .filter(User.id != current_user.id)
        .order_by(Student.name.asc())
        .all()
    )
    return render_template(
        "chat/chat.html",
        dm_target=target_user,
        students=students,
    )


@bp.get("/api/history/global")
@login_required
def api_global_history():
    """Return paginated global chat history as JSON."""
    page = max(request.args.get("page", 1, type=int), 1)
    per_page = min(request.args.get("per_page", 50, type=int), 100)

    pagination = (
        Message.query
        .filter_by(room_id="global", is_deleted=False)
        .order_by(Message.timestamp.asc())
        .paginate(page=page, per_page=per_page, error_out=False)
    )

    return jsonify({
        "messages": [m.to_dict() for m in pagination.items],
        "page": pagination.page,
        "total_pages": pagination.pages,
        "total": pagination.total,
    })


@bp.get("/api/history/dm/<int:user_id>")
@login_required
def api_dm_history(user_id):
    """Return paginated DM history between current user and specified user."""
    page = max(request.args.get("page", 1, type=int), 1)
    per_page = min(request.args.get("per_page", 50, type=int), 100)

    pagination = (
        Message.query
        .filter(
            Message.is_deleted == False,  # noqa: E712
            Message.room_id.is_(None),
            or_(
                and_(Message.sender_id == current_user.id, Message.recipient_id == user_id),
                and_(Message.sender_id == user_id, Message.recipient_id == current_user.id),
            ),
        )
        .order_by(Message.timestamp.asc())
        .paginate(page=page, per_page=per_page, error_out=False)
    )

    return jsonify({
        "messages": [m.to_dict() for m in pagination.items],
        "page": pagination.page,
        "total_pages": pagination.pages,
        "total": pagination.total,
    })


@bp.get("/api/recent-dms")
@login_required
def api_recent_dms():
    """Return list of users the current user has recently DM'd with."""
    # Subquery: all distinct user IDs the current user has messaged with
    sent_to = (
        db.session.query(Message.recipient_id.label("other_id"))
        .filter(
            Message.sender_id == current_user.id,
            Message.recipient_id.isnot(None),
            Message.is_deleted == False,  # noqa: E712
        )
        .distinct()
    )

    received_from = (
        db.session.query(Message.sender_id.label("other_id"))
        .filter(
            Message.recipient_id == current_user.id,
            Message.is_deleted == False,  # noqa: E712
        )
        .distinct()
    )

    combined = sent_to.union(received_from).subquery()

    users = (
        User.query
        .join(combined, User.id == combined.c.other_id)
        .join(Student, Student.user_id == User.id)
        .filter(Student.is_deleted == False)  # noqa: E712
        .order_by(User.name.asc())
        .all()
    )

    result = []
    for user in users:
        # Get the latest message in this conversation
        latest = (
            Message.query
            .filter(
                Message.is_deleted == False,  # noqa: E712
                Message.room_id.is_(None),
                or_(
                    and_(Message.sender_id == current_user.id, Message.recipient_id == user.id),
                    and_(Message.sender_id == user.id, Message.recipient_id == current_user.id),
                ),
            )
            .order_by(Message.timestamp.desc())
            .first()
        )
        photo = None
        if user.student:
            photo = user.student.photo

        result.append({
            "id": user.id,
            "name": user.name,
            "photo": photo,
            "last_message": latest.content[:50] if latest else "",
            "last_timestamp": latest.timestamp.isoformat() if latest else None,
        })

    # Sort by latest message timestamp descending
    result.sort(key=lambda x: x["last_timestamp"] or "", reverse=True)

    return jsonify({"users": result})
