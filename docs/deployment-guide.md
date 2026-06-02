# Deployment Guide (Render or Railway)

## 1) Push Project to GitHub
- Create a new GitHub repository.
- Push this project to the repository.
- Keep uploads ignored in git (already configured):
  - app/static/uploads/
  - static/uploads/

## 2) Required Environment Variables
Set these in Render or Railway:
- APP_ENV=production
- SECRET_KEY=<long-random-secret>
- DATABASE_URL=<postgres connection string>
- MAX_CONTENT_LENGTH=5242880
- LOG_LEVEL=INFO

Notes:
- The app supports both DATABASE_URL and DATABASE_URI.
- postgres:// URLs are auto-normalized to postgresql+psycopg2:// in config.

## 3) Render Deployment
1. Create a new Web Service from the GitHub repo.
2. Build command:
   pip install -r requirements.txt
3. Start command:
   gunicorn --worker-class eventlet -w 1 run:app --timeout 120
4. Add a PostgreSQL database in Render and set DATABASE_URL from Render Postgres.
5. Mount a persistent Render Disk to store uploads.

Render Disk path recommendation:
- Mount disk to app/static/uploads

Gunicorn tuning note:
- Start with --workers 2 --threads 4 for small/medium instances.
- Increase workers for CPU-heavy load.
- Increase threads for I/O-heavy traffic.
- Always monitor memory before scaling workers.

## 4) Railway Deployment
1. Create a new Railway project from the GitHub repo.
2. Add PostgreSQL plugin/service.
3. Set environment variables listed above.
4. Set start command:
   gunicorn --worker-class eventlet -w 1 run:app --timeout 120
5. Add Railway Volume and map it to:
   app/static/uploads

## 5) Static Files and Uploads
- App static assets are served from app/static.
- User-generated uploads are stored under app/static/uploads.
- Use persistent storage:
  - Render Disk -> app/static/uploads
  - Railway Volume -> app/static/uploads
- Do not commit uploads to git.

## 6) SQLite (dev) to PostgreSQL (prod)
- Local development:
  - APP_ENV=development
   - DATABASE_URL=sqlite:///batch_community.db
- Production:
  - APP_ENV=production
  - DATABASE_URL=<postgres url>
- Config automatically switches by APP_ENV and URL value.

## 7) Local Run Instructions
1. Create and activate virtual environment.
2. Install dependencies:
   pip install -r requirements.txt
3. Initialize database and upload folders:
   python init_db.py
4. Seed admin and sample students:
   python scripts/seed_data.py
5. Run app locally:
   python run.py

## 8) Final Production Checklist
- DEBUG is disabled in production (APP_ENV=production).
- SECRET_KEY is set to a strong random value.
- Secure cookies are enabled in production:
  - SESSION_COOKIE_SECURE=true
  - SESSION_COOKIE_HTTPONLY=true
  - REMEMBER_COOKIE_SECURE=true
- Session expiry is set (PERMANENT_SESSION_LIFETIME=30 minutes).
- Route-scoped rate limits are active for critical routes (login/change password/admin actions).
- First-login before_request gate is active with dynamic request.endpoint/path checks.
- JSON schema validation and no_autoflush transaction patterns are active in approval workflow.
- Upload validation checks both extension and MIME, with strict commonpath traversal guard.

## 9) Backup Strategy (Basic)
- Use managed PostgreSQL automated backups (daily snapshots minimum).
- Export logical dumps on schedule:
  - pg_dump to object storage (S3/Blob/GCS) with retention.
- Back up uploads volume/disk separately from DB backups.
- Test restore procedure at least once per month.
