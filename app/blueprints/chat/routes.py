from flask import jsonify, render_template, request
from flask_login import current_user, login_required
from sqlalchemy import or_, and_, case, func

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
    page = max(request.args.get("page", 1, type=int) or 1, 1)
    per_page = max(1, min(request.args.get("per_page", 50, type=int) or 50, 100))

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
    page = max(request.args.get("page", 1, type=int) or 1, 1)
    per_page = max(1, min(request.args.get("per_page", 50, type=int) or 50, 100))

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
    """Return list of users the current user has recently DM'd with, optimized to avoid N+1 queries."""
    other_id_expr = case(
        (Message.sender_id == current_user.id, Message.recipient_id),
        else_=Message.sender_id
    )

    # Subquery: get the maximum message id for each conversation partner
    max_msg_id_sub = (
        db.session.query(
            other_id_expr.label("other_id"),
            func.max(Message.id).label("max_id")
        )
        .filter(
            Message.is_deleted == False,  # noqa: E712
            Message.room_id.is_(None),
            or_(
                Message.sender_id == current_user.id,
                Message.recipient_id == current_user.id
            )
        )
        .group_by(other_id_expr)
        .subquery()
    )

    # Main query: join the max_msg_id subquery to messages, users, and students
    latest_messages = (
        db.session.query(
            User,
            Student.photo,
            Message.content,
            Message.timestamp
        )
        .join(max_msg_id_sub, max_msg_id_sub.c.max_id == Message.id)
        .join(User, User.id == max_msg_id_sub.c.other_id)
        .join(Student, Student.user_id == User.id)
        .filter(Student.is_deleted == False)  # noqa: E712
        .order_by(Message.timestamp.desc())
        .all()
    )

    result = []
    for user, photo, content, timestamp in latest_messages:
        result.append({
            "id": user.id,
            "name": user.name,
            "photo": photo,
            "last_message": content[:50] if content else "",
            "last_timestamp": timestamp.isoformat() if timestamp else None,
        })

    return jsonify({"users": result})
