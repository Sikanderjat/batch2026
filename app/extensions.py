import os

from flask_bcrypt import Bcrypt
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_login import LoginManager
from flask_moment import Moment
from flask_socketio import SocketIO
from flask_wtf.csrf import CSRFProtect

from database.db import db


from flask_migrate import Migrate

bcrypt = Bcrypt()
csrf = CSRFProtect()
login_manager = LoginManager()
limiter = Limiter(key_func=get_remote_address, default_limits=[])
moment = Moment()
migrate = Migrate()

# CORS origins for SocketIO — read from env var (comma-separated).
# Empty/missing = no cross-origin allowed (safest default).
_raw_cors = os.getenv("SOCKETIO_CORS_ORIGINS", "")
_cors_origins = [o.strip() for o in _raw_cors.split(",") if o.strip()] or []
redis_url = os.getenv("REDIS_URL")

socketio = SocketIO(
    cors_allowed_origins=_cors_origins, 
    manage_session=False,
    message_queue=redis_url if redis_url else None
)

redis_client = None

def init_redis(app):
    global redis_client
    if redis_url:
        import redis
        try:
            redis_client = redis.from_url(redis_url)
            redis_client.ping()
        except Exception as e:
            app.logger.error(f"Failed to connect to Redis: {e}")
            redis_client = None
