from flask_sqlalchemy import SQLAlchemy


# Keep autoflush disabled globally to avoid premature writes in strict workflows.
db = SQLAlchemy(session_options={"autoflush": False})
