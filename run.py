from app import create_app
from app.extensions import socketio


app = create_app()


if __name__ == "__main__":
	is_debug = app.config.get("DEBUG", False)
	socketio.run(app, host="0.0.0.0", port=5000, debug=is_debug, allow_unsafe_werkzeug=is_debug)
