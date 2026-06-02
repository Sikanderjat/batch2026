"""
WebSocket event handlers for the real-time chat system.

Events:
    connect / disconnect      — session lifecycle
    join_room / leave_room    — subscribe to global or DM rooms
    send_message              — persist + broadcast a message
    delete_message            — admin-only soft-delete + broadcast removal
    admin_monitor             — admin-only: fetch any DM conversation
"""

import time
from collections import defaultdict

from markupsafe import escape

from flask import request as flask_request
from flask_login import current_user
from flask_socketio import emit, join_room, leave_room

from app.extensions import socketio
from app.models.message import Message
from app.models.user import User
from database.db import db


def _get_dm_room(user_id_1, user_id_2):
    """Derive a deterministic private room name from two user IDs."""
    try:
        low, high = sorted([int(user_id_1), int(user_id_2)])
        return f"dm_{low}_{high}"
    except (ValueError, TypeError):
        return None


# ─── Rate limiting for chat messages ────────────────────────────────
# Max 10 messages per 10 seconds.
_MSG_RATE_LIMIT = 10
_MSG_RATE_WINDOW = 10  # seconds
_user_msg_timestamps: dict[int, list[float]] = defaultdict(list)

def _is_rate_limited(user_id: int) -> bool:
    """Return True if the user has exceeded the message rate limit."""
    from app.extensions import redis_client
    now_float = time.time()
    now_int = int(now_float)
    
    if redis_client:
        key = f"chat_rate_limit:{user_id}"
        try:
            pipe = redis_client.pipeline()
            pipe.zremrangebyscore(key, 0, now_int - _MSG_RATE_WINDOW)
            pipe.zadd(key, {f"{now_int}:{now_float}": now_int})
            pipe.zcard(key)
            pipe.expire(key, _MSG_RATE_WINDOW + 1)
            results = pipe.execute()
            count = results[2]
            return count > _MSG_RATE_LIMIT
        except Exception:
            pass # Fallback to memory on error

    # Fallback to memory
    timestamps = _user_msg_timestamps[user_id]
    _user_msg_timestamps[user_id] = [t for t in timestamps if now_float - t < _MSG_RATE_WINDOW]
    if len(_user_msg_timestamps[user_id]) >= _MSG_RATE_LIMIT:
        return True
    _user_msg_timestamps[user_id].append(now_float)
    return False


# ─── Connection lifecycle ────────────────────────────────────────────

from flask_wtf.csrf import validate_csrf
from flask import current_app

@socketio.on("connect")
def handle_connect():
    if not current_user.is_authenticated:
        return False  # reject the connection

    csrf_token = flask_request.args.get("csrf_token")
    if not csrf_token:
        current_app.logger.warning(f"Connection rejected: No CSRF token provided for user {current_user.id}")
        return False

    try:
        validate_csrf(csrf_token)
    except Exception as e:
        current_app.logger.warning(f"Connection rejected: CSRF token validation failed for user {current_user.id}: {e}")
        return False


@socketio.on("disconnect")
def handle_disconnect():
    pass


# ─── Room management ────────────────────────────────────────────────

@socketio.on("join_room")
def handle_join_room(data):
    if not current_user.is_authenticated:
        return

    room_type = data.get("type", "global")

    if room_type == "global":
        room = "global"
        join_room(room)
        emit("status", {
            "message": f"{current_user.name} joined the community chat.",
            "room": room,
        }, to=room)

    elif room_type == "dm":
        target_id = data.get("target_id")
        if not target_id:
            return
        try:
            target_id_int = int(target_id)
        except (ValueError, TypeError):
            return
        # Verify target user exists
        target = User.query.get(target_id_int)
        if not target:
            return
        room = _get_dm_room(current_user.id, target_id_int)
        if not room:
            return
        join_room(room)
        emit("status", {
            "message": f"{current_user.name} joined the conversation.",
            "room": room,
        }, to=room)


@socketio.on("leave_room")
def handle_leave_room(data):
    if not current_user.is_authenticated:
        return

    room = data.get("room")
    if room:
        leave_room(room)


# ─── Messaging ───────────────────────────────────────────────────────

@socketio.on("send_message")
def handle_send_message(data):
    if not current_user.is_authenticated:
        return

    # Rate limiting: max 10 messages per 10 seconds per user
    if _is_rate_limited(current_user.id):
        emit("error", {"message": "You are sending messages too quickly. Please slow down."})
        return

    raw_content = (data.get("content") or "").strip()
    if not raw_content or len(raw_content) > 2000:
        return

    # XSS sanitization
    safe_content = str(escape(raw_content))

    msg_type = data.get("type", "global")

    if msg_type == "global":
        try:
            msg = Message(
                sender_id=current_user.id,
                recipient_id=None,
                room_id="global",
                content=safe_content,
            )
            db.session.add(msg)
            db.session.commit()
        except Exception:
            db.session.rollback()
            return

        emit("new_message", msg.to_dict(), to="global")

    elif msg_type == "dm":
        target_id = data.get("target_id")
        if not target_id:
            return

        try:
            target_id = int(target_id)
        except (ValueError, TypeError):
            return

        # Verify sender is part of this DM or is an admin
        if current_user.id != target_id and current_user.role != "admin":
            target = User.query.get(target_id)
            if not target:
                return

        room = _get_dm_room(current_user.id, target_id)
        if not room:
            return

        try:
            msg = Message(
                sender_id=current_user.id,
                recipient_id=target_id,
                room_id=None,
                content=safe_content,
            )
            db.session.add(msg)
            db.session.commit()
        except Exception:
            db.session.rollback()
            return

        emit("new_message", msg.to_dict(), to=room)

        # Also emit to the sender's personal notification channel
        # so the DM shows up in their recent list if they're not in the room
        emit("dm_notification", {
            "from_id": current_user.id,
            "from_name": current_user.name,
            "preview": safe_content[:50],
        }, to=f"user_{target_id}")


# ─── Admin: Delete message ──────────────────────────────────────────

@socketio.on("delete_message")
def handle_delete_message(data):
    if not current_user.is_authenticated:
        return
    if getattr(current_user, "role", None) != "admin":
        emit("error", {"message": "Unauthorized"})
        return

    message_id = data.get("message_id")
    if not message_id:
        return

    try:
        message_id_int = int(message_id)
    except (ValueError, TypeError):
        return

    msg = Message.query.get(message_id_int)
    if not msg:
        return

    try:
        msg.is_deleted = True
        db.session.commit()
    except Exception:
        db.session.rollback()
        return

    # Determine which room to broadcast the deletion to
    if msg.room_id == "global":
        room = "global"
    elif msg.recipient_id:
        room = _get_dm_room(msg.sender_id, msg.recipient_id)
    else:
        room = "global"

    emit("message_deleted", {"message_id": msg.id}, to=room)


# ─── Admin: Monitor any conversation ────────────────────────────────

@socketio.on("admin_monitor")
def handle_admin_monitor(data):
    if not current_user.is_authenticated:
        return
    if getattr(current_user, "role", None) != "admin":
        emit("error", {"message": "Unauthorized"})
        return

    user1_id = data.get("user1_id")
    user2_id = data.get("user2_id")
    limit = max(1, min(data.get("limit", 100), 500))
    offset = max(0, data.get("offset", 0))

    if not user1_id or not user2_id:
        return

    try:
        user1_id = int(user1_id)
        user2_id = int(user2_id)
    except (ValueError, TypeError):
        return

    from sqlalchemy import or_, and_

    messages = (
        Message.query
        .filter(
            or_(
                and_(Message.sender_id == user1_id, Message.recipient_id == user2_id),
                and_(Message.sender_id == user2_id, Message.recipient_id == user1_id),
            ),
        )
        .order_by(Message.timestamp.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    emit("admin_monitor_response", {
        "user1_id": user1_id,
        "user2_id": user2_id,
        "messages": [m.to_dict() for m in reversed(messages)],
        "offset": offset + len(messages),
        "has_more": len(messages) == limit
    })


# ─── Personal notification room ─────────────────────────────────────
# Each user automatically joins a personal room on connect
# so they can receive DM notifications even when not in the DM room.

@socketio.on("join_personal")
def handle_join_personal():
    if not current_user.is_authenticated:
        return
    join_room(f"user_{current_user.id}")
