# Batch 2026 Community Portal

Welcome to the **Batch 2026 Community Portal**, a private, feature-rich web platform designed to connect alumni, share memories, organize events, post on the interactive wall, and chat in real-time.

Built with security, stability, and production-readiness in mind.

---

## 🚀 Key Features

*   **Student Directory & Yearbook:** Browse students, search by name/company (protected from wildcard injection), and view profile details.
*   **Real-Time Global Chat:** Direct messaging and a global chatroom utilizing Flask-SocketIO with WebSocket fallback, protected against WebSocket CSRF/CSWSH and message flooding.
*   **Interactive Wall:** Leave messages or anonymous notes for your classmates.
*   **Memories Gallery:** Upload images and view categorized batch memories.
*   **Events Calendar:** Discover upcoming and past events with a clean timezone-safe interface.
*   **Robust Admin Control Panel:** Secure portal to approve/reject student profile updates, manage events, and curate memories.
*   **Secure Authentication System:** Incorporates password complexity requirements, account lockout protection after failed login attempts, and strict rate limits.

---

## 🛠️ Tech Stack

*   **Backend:** Python (Flask, Flask-SQLAlchemy, Flask-SocketIO, Flask-Login, Flask-Bcrypt, Flask-Limiter, WTForms)
*   **Frontend:** HTML5, Semantic CSS, JavaScript (Vanilla ES6, Socket.IO client)
*   **Production Server:** Gunicorn with `eventlet` worker class (supports high concurrency and WebSocket persistence)
*   **Database:** PostgreSQL (Production) / SQLite (Development)

---

## 🔐 Production-Readiness & Security Features

The application was audited and systematically hardened to meet corporate security standards:

1.  **WebSocket CSRF Protection:** Client handshakes verify matching CSRF tokens before establishing a WebSocket connection to prevent cross-site WebSocket hijacking.
2.  **Strict WebSocket CORS:** Wildcard CORS is disabled in production. Origin restrictions are driven by the `SOCKETIO_CORS_ORIGINS` environment variable.
3.  **Account Lockout (MED-5):** Multiple login failures (5) temporarily lock the targeted email address for 15 minutes to defeat brute-force attacks.
4.  **Password Complexity (MED-4):** Requires new accounts to have a minimum of 8 characters containing at least one uppercase letter, one lowercase letter, one digit, and one special character.
5.  **SQL Wildcard Escaping (MED-1):** Escapes wildcard character injections (`%`, `_`) in user-supplied search inputs during SQL `ILIKE` queries.
6.  **Secure Default Passwords (HIGH-2):** Removed hardcoded credentials. All seed data and registration flows generate high-entropy random passwords using cryptographically secure methods (`secrets`).
7.  **Production Hardening (CRIT-4 & HIGH-6):** Werkzeug's unsafe debugger is disabled in production mode. The system automatically crashes during startup if a secure `SECRET_KEY` is not provided in the environment.

---

## 📦 Installation & Setup

### 1. Prerequisites
Make sure you have **Python 3.8+** and **pip** installed.

### 2. Clone and Setup Environment
```bash
# Clone the repository
git clone <repository-url>
cd batch-2026

# Create a virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Environment Configuration
Copy the `.env.example` file to `.env` and fill in your custom configurations:
```bash
cp .env.example .env
```
Ensure you set:
*   `SECRET_KEY`: A cryptographically secure random string.
*   `FLASK_CONFIG`: `production` or `development`.
*   `DATABASE_URL`: PostgreSQL connection string (defaults to local SQLite if not provided).
*   `SOCKETIO_CORS_ORIGINS`: Comma-separated list of allowed origins.
*   `INSTA_USERNAME` / `INSTA_PASSWORD`: Credentials for downloading profile pics.

### 4. Database Setup & Seeding
To initialize the database and populate seed data:
```bash
# Create schema & tables, generate seed data
python scripts/seed_data.py
```

---

## 🏃 Running the Application

### Development Mode
Runs the local development server with live reloading enabled:
```bash
python run.py
```
Access the application at `http://localhost:5000`.

### Production Deployment
In production, run the application using Gunicorn with the Socket.IO-compatible `eventlet` worker class (configured in `Procfile`):
```bash
gunicorn --worker-class eventlet -w 1 run:app --timeout 120
```

---

## 🧪 Testing and Verification

To verify that the application imports and initializes correctly:
```bash
# Verify all packages and routes compile & import without errors
python -c "from app import create_app; app = create_app()"
```
