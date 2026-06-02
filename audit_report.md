Project Overview
Private Batch 2026 community portal built with Flask, Flask-SQLAlchemy, Flask-Login, Flask-WTF, Flask-SocketIO, PostgreSQL/SQLite, Jinja templates, and admin/student/chat workflows.

Architecture Analysis
Monolithic Flask app organized by blueprints: auth, students, profiles, admin, chat. Models live under app/models; deployment uses gunicorn + eventlet via Procfile.

Architecture is serviceable for a small portal, but production discipline is incomplete: no migration history, no CI/deployment manifest beyond Procfile, weak schema evolution, unpaginated admin surfaces, and duplicated upload/path helpers.

Functional Findings
Wall page crashes at runtime
Severity: Critical. Root Cause: and_() is used but never imported.
Exact File(s): app/blueprints/students/routes.py:13, app/blueprints/students/routes.py:434
Risk Level: Deployment blocker.
Recommended Fix: Import and_ from SQLAlchemy and add route coverage for /students/wall.

Profile update “concurrency block” is not implemented
Severity: Medium. Root Cause: existing pending request is silently deleted/replaced despite docs claiming a concurrency block.
Exact File(s): app/blueprints/students/routes.py:274-286, docs/verification-checklist.md:29
Risk Level: Lost moderation history.
Recommended Fix: Reject or explicitly supersede pending edits with audit trail.

Chat endpoints accept invalid pagination values
Severity: Medium. Root Cause: per_page is capped only with min(...), not lower-bounded.
Exact File(s): app/blueprints/chat/routes.py:62, app/blueprints/chat/routes.py:84
Risk Level: API errors from per_page=0 or negative values.
Recommended Fix: Clamp with max(1, min(value, 100)).

WebSocket handlers can throw on malformed IDs
Severity: Medium. Root Cause: direct int(...) conversion on untrusted socket payloads.
Exact File(s): app/chat_events.py:164, app/chat_events.py:212, app/chat_events.py:250-251
Risk Level: noisy 500s / connection instability.
Recommended Fix: validate payload schema and return controlled socket errors.

Security Findings
DOM XSS risk in chat rendering
Severity: Critical. Root Cause: API/socket values are interpolated into innerHTML.
Exact File(s): app/templates/chat/chat.html:733-747, app/templates/chat/chat.html:772-786, app/templates/admin/monitoring.html:481-488
Risk Level: Account/session compromise if stored names/content reach these renderers.
Recommended Fix: render with textContent, DOM node construction, or strict client escaping.

User-controlled profile URLs allow javascript: links
Severity: High. Root Cause: social/profile fields are used directly as href.
Exact File(s): app/templates/students/profile.html:72-75
Risk Level: stored XSS via profile links.
Recommended Fix: validate URL schemes server-side and add rel="noopener noreferrer".

Rate limiting and lockout state are in-memory by default
Severity: High. Root Cause: memory:// limiter storage and module-level failed-login map.
Exact File(s): config.py:27, app/extensions.py:17, app/blueprints/auth/routes.py:20
Risk Level: bypass across workers/restarts; not production reliable.
Recommended Fix: require Redis or another shared limiter store in production.

No global security headers
Severity: High. Root Cause: app only sets cache headers.
Exact File(s): app/__init__.py:123-130
Risk Level: XSS/clickjacking downgrade exposure.
Recommended Fix: add CSP, HSTS, X-Frame-Options/frame-ancestors, Referrer-Policy, and X-Content-Type-Options.

External CDN scripts lack SRI/pinning
Severity: Medium. Root Cause: runtime loads Tailwind and Socket.IO from third-party CDNs.
Exact File(s): app/templates/base.html:13, app/templates/chat/chat.html:539, app/templates/admin/monitoring.html:337
Risk Level: supply-chain and availability risk.
Recommended Fix: bundle/static-host assets or pin with SRI and CSP.

Temporary passwords are flashed in UI
Severity: Medium. Root Cause: generated credential is displayed in a browser flash message.
Exact File(s): app/blueprints/admin/routes.py:145
Risk Level: shoulder-surfing, logs/screenshots, accidental disclosure.
Recommended Fix: one-time reset flow or secure out-of-band delivery.

Performance Findings
N+1 query pattern in recent DMs
Severity: High. Root Cause: latest message query inside loop.
Exact File(s): app/blueprints/chat/routes.py:144-156
Risk Level: slow chat sidebar as users/conversations grow.
Recommended Fix: query latest messages with window functions/subqueries.

Admin pages load all rows
Severity: Medium. Root Cause: .all() on students/events/memories/profile edits.
Exact File(s): app/blueprints/admin/routes.py:70, 347, 502, 619
Risk Level: slow admin pages and memory growth.
Recommended Fix: paginate and add filters/search.

Leading-wildcard searches are expensive
Severity: Medium. Root Cause: ILIKE '%term%' on text/JSON-like fields.
Exact File(s): app/blueprints/students/routes.py:122, 128, 352, 442
Risk Level: table scans in production.
Recommended Fix: trigram indexes or normalized searchable tables.

Code Quality Findings
Tests are shallow and do not cover real routes
Severity: High. Root Cause: current tests mostly exercise models/manual DB logic.
Exact File(s): tests/test_portal.py
Risk Level: route crashes like the wall bug escape CI.
Recommended Fix: add integration tests for every route, form, auth role, upload, and chat API.

Docs claim features not present or mismatched
Severity: Medium. Root Cause: documentation drift.
Exact File(s): docs/deployment-guide.md:84-87, README.md:70, config.py:24, config.py:61
Risk Level: incorrect production operation.
Recommended Fix: align docs with code or implement the documented behavior.

Database Findings
No migration history
Severity: Critical. Root Cause: migrations contains only .gitkeep; production uses db.create_all().
Exact File(s): migrations/.gitkeep, init_db.py:28
Risk Level: schema cannot be safely evolved or reproduced.
Recommended Fix: add Flask-Migrate/Alembic migrations and deploy via migration commands.

Model/schema drift for pending update partial index
Severity: High. Root Cause: model uses sqlite_where only, while schema.sql has a PostgreSQL partial index.
Exact File(s): app/models/profile_edit_request.py:16, app/models/schema.sql
Risk Level: wrong uniqueness behavior if created from models on PostgreSQL.
Recommended Fix: add postgresql_where or manage via migrations.

Missing operational indexes
Severity: Medium. Root Cause: only a few indexes exist.
Exact File(s): app/models/event.py, app/models/memory.py, app/models/wall_message.py, app/models/profile_edit_request.py
Risk Level: slow list/sort/filter paths.
Recommended Fix: index event date, memory created/category, wall created/author, update status/requested_at.

Deployment Findings
Production DB fallback points to localhost credentials
Severity: High. Root Cause: production config defaults to postgresql+psycopg2://user:password@localhost....
Exact File(s): config.py:38
Risk Level: failed deploy or accidental wrong DB target.
Recommended Fix: require DATABASE_URL in production, same as SECRET_KEY.

WebSocket deployment command mismatch
Severity: High. Root Cause: Procfile uses eventlet worker, docs recommend threaded gunicorn commands that are not Socket.IO equivalent.
Exact File(s): Procfile:1, docs/deployment-guide.md:27, docs/deployment-guide.md:45
Risk Level: broken WebSocket behavior in production.
Recommended Fix: document and use one tested eventlet/gevent deployment command.

Critical Issues
Wall page runtime crash from missing and_ import.
Missing migrations / no safe schema deployment path.
DOM XSS risk from innerHTML rendering of untrusted values.
High Priority Issues
User-controlled unsafe profile links.
In-memory lockout/rate-limit state.
Production DB fallback to localhost placeholder credentials.
PostgreSQL partial-index mismatch.
N+1 chat query.
WebSocket deployment command mismatch.
Insufficient integration test coverage.
Medium Priority Issues
Unpaginated admin pages.
Missing security headers.
CDN scripts without SRI/pinning.
Invalid chat pagination edge cases.
WebSocket payload validation gaps.
Documentation drift.
Missing indexes.
Low Priority Issues
Empty package marker files are expected, but empty unused packages like repositories and schemas suggest unfinished architecture.
Duplicated upload-root/path-removal helpers across admin/student routes.
Production Readiness Score (0-100)
46/100

Deployment Blockers
Fix wall route crash.
Add real migration strategy and reconcile schema drift.
Remove DOM XSS surfaces.
Validate production deployment command for Socket.IO.
Require production DATABASE_URL and shared rate-limit storage.
Top 20 Issues To Fix Before Production
Missing and_ import crashes wall.
No migrations.
Chat/admin DOM XSS via innerHTML.
Unsafe profile href values.
PostgreSQL partial-index mismatch.
Production DB fallback.
In-memory rate limits/lockouts.
WebSocket deployment mismatch.
N+1 recent DM query.
Unpaginated admin lists.
Missing security headers.
Weak route test coverage.
Invalid chat pagination bounds.
Socket payload validation gaps.
Temporary password disclosure in flash.
Documentation drift.
Missing indexes.
CDN dependency risk.
Pending update replacement loses moderation history.
Uploaded media/storage deployment strategy needs formal backup/retention validation.
Recommended Fix Order
Production blockers: wall crash, migrations, schema drift, production config.
Security: XSS, unsafe links, headers, shared limiter store.
Deployment: Socket.IO command, persistent uploads, backup/restore.
Performance: N+1 queries, pagination, indexes.
Quality: integration tests and documentation cleanup.