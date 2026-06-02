You are acting as a Principal Software Architect, Senior Security Engineer, Senior DevOps Engineer, Senior Database Engineer, and Senior Flask Production Reviewer.

Your mission is to transform this repository into a production-ready application.

---

## OPERATING MODE

Before changing anything:

1. Analyze the entire repository.
2. Build a complete dependency map.
3. Understand all routes, models, migrations, templates, Socket.IO events, authentication flows, uploads, admin systems, and deployment configurations.
4. Verify every audit finding before implementation.
5. Never blindly apply changes.
6. Preserve existing functionality unless a change is required for security, stability, scalability, or correctness.
7. Production quality is more important than minimizing code changes.

---

# PRIMARY OBJECTIVE

Implement all production-readiness improvements required to eliminate:

* Critical Issues
* High Severity Issues
* Medium Severity Issues

while ensuring:

* No regressions
* No broken routes
* No broken migrations
* No broken templates
* No broken Socket.IO functionality
* No broken authentication

---

# PHASE 1 — FULL REPOSITORY AUDIT

Before writing code:

Generate a detailed analysis of:

### Architecture

* Flask app factory
* Blueprints
* Models
* Services
* Middleware
* Authentication
* Authorization
* Database layer
* Migrations
* Socket.IO
* Static asset pipeline

### Security

Inspect for:

* Authentication bypasses
* Authorization flaws
* CSRF weaknesses
* XSS vectors
* SSRF risks
* Open redirects
* Injection risks
* File upload vulnerabilities
* Session security issues
* Cookie security issues
* Information leakage
* Rate-limit weaknesses
* Socket abuse vectors

### Database

Inspect:

* Schema design
* Indexes
* Foreign keys
* Constraints
* Migration history
* Query efficiency
* Transaction handling

### Performance

Inspect:

* N+1 queries
* Missing indexes
* Unbounded queries
* Memory-heavy endpoints
* Chat scalability
* Upload scalability

### Deployment

Inspect:

* WSGI/ASGI setup
* Procfile
* Environment configuration
* Secrets handling
* Logging
* Monitoring
* CI/CD readiness

Do not modify anything until this phase is completed.

---

# PHASE 2 — FIX CRITICAL ISSUES

---

## 1. Rebuild Migration Strategy

Current audit indicates:

* Broken baseline migration
* Invalid migration chain
* Duplicate index creation
* create_all mixed with Alembic

Required:

### Make Alembic the single source of truth

Remove dependency on:

* schema.sql
* db.create_all()
* manual schema creation

Create:

* clean migration chain
* reliable fresh database setup
* reliable upgrade path

Requirements:

* Fresh DB must migrate successfully
* Existing DB must upgrade successfully
* No duplicate indexes
* No migration conflicts

Generate migration validation tests.

---

## 2. Fail Closed Production Configuration

Current risk:

Application silently falls back to development mode.

Required:

If:

APP_ENV missing
APP_ENV invalid

Application must:

* refuse startup
* produce clear error

Production must never run using development configuration.

---

## 3. Secret Management

Remove all insecure defaults.

Requirements:

SECRET_KEY must:

* be required in production
* fail startup if absent

Add validation for:

* SECRET_KEY
* DATABASE_URL
* REDIS_URL

in production.

---

## 4. Production Rate Limiting

Replace:

memory://

with:

Redis-backed rate limiting.

Requirements:

* distributed safe
* multi-worker safe
* survives restarts

Implement:

* Flask-Limiter Redis backend
* production configuration
* graceful fallback for development

---

## 5. Socket.IO Abuse Protection

Current message throttling uses process memory.

Replace with:

Redis-backed throttling.

Requirements:

* multi-instance safe
* horizontally scalable
* configurable limits
* anti-spam controls

Protect:

* DM messaging
* room messaging
* monitoring channels

---

# PHASE 3 — DEPLOYMENT HARDENING

---

## Replace Eventlet

Current deployment uses Eventlet.

Design a modern deployment architecture using:

Option A:

Gunicorn + Gevent

or

Option B:

ASGI migration
(Uvicorn + Socket.IO)

Choose whichever requires fewer application changes.

Implement:

* worker configuration
* scaling guidance
* production startup scripts

---

## Add Health Monitoring

Create:

/health

Returns:

* database status
* redis status
* application status

HTTP 200 only when healthy.

---

## Logging

Implement:

structured logging

Requirements:

* request logging
* auth logging
* admin actions
* upload failures
* Socket.IO events
* exception logging

Never expose stack traces to users.

---

# PHASE 4 — SECURITY HARDENING

---

## CSP

Replace weak CSP.

Current policy allows:

* unsafe-inline
* overly broad sources

Implement:

* nonce-based CSP
  or
* hash-based CSP

Restrict:

* scripts
* styles
* images
* websocket origins

to minimum required.

---

## External Links

Add:

rel="noopener noreferrer"

for every:

target="_blank"

link.

---

## Exception Leakage

Remove all UI-facing exception strings.

Replace:

flash(str(exception))

with:

* server-side logging
* generic user messages

---

## Upload Security

Audit all uploads.

Ensure:

* MIME validation
* extension validation
* file size validation
* filename sanitization
* image processing validation

No trust in client-provided filenames.

---

# PHASE 5 — CHAT SYSTEM HARDENING

---

Review:

* DM authorization
* Room authorization
* Deleted users
* Deactivated users
* Admin monitoring

Implement:

### Valid DM Targets

Only allow:

* active users
* approved users

unless admin override exists.

---

### Pagination

Remove all:

.all()

calls on large message collections.

Implement:

* cursor pagination
* page-based pagination

where appropriate.

---

### Query Optimization

Eliminate:

N+1 queries

Use:

* joinedload
* selectinload
* eager loading

where appropriate.

---

### Database Indexes

Create optimized indexes for:

Messages

Examples:

(room_id, is_deleted, timestamp)

(sender_id, recipient_id, timestamp)

and other verified access patterns.

---

# PHASE 6 — FRONTEND STABILITY

---

Audit all templates.

Fix:

* missing assets
* broken references
* unused assets

Requirements:

No template may reference:

* nonexistent CSS
* nonexistent JS

Build a proper static asset structure.

---

# PHASE 7 — DATABASE IMPROVEMENTS

---

Review:

all models.

Add:

* proper foreign key constraints
* explicit ondelete behavior
* uniqueness constraints where appropriate

Verify:

* cascade rules
* orphan prevention
* data integrity

---

# PHASE 8 — TESTING

Expand coverage significantly.

Add:

### Authentication Tests

* login
* logout
* registration
* password change

### Authorization Tests

* admin access
* student access
* forbidden access

### Upload Tests

* valid uploads
* invalid uploads
* malicious uploads

### Chat Tests

* DM permissions
* room permissions
* throttling

### Migration Tests

* fresh database
* upgrade path
* rollback validation

### Security Tests

* CSRF
* XSS
* CSP headers
* session security

Target:

Minimum 80% meaningful coverage.

---

# PHASE 9 — DEVOPS & CI/CD

Create:

GitHub Actions workflow.

Pipeline must:

1. Install dependencies
2. Run linting
3. Run tests
4. Validate migrations
5. Run security checks
6. Build deployment artifact

Pipeline fails on any error.

---

# PHASE 10 — DOCUMENTATION

Update all documentation.

Generate:

## Deployment Guide

Include:

* environment variables
* Redis setup
* PostgreSQL setup
* migration process
* scaling strategy

## Operations Guide

Include:

* backups
* rollback procedure
* monitoring
* troubleshooting

## Security Guide

Include:

* secrets management
* CSP policy
* upload restrictions
* rate limits

---

# FINAL DELIVERY REQUIREMENTS

Before finishing:

Provide a report containing:

### Files Modified

For every file:

* file path
* reason for change

### Security Improvements

List all implemented fixes.

### Performance Improvements

List all optimizations.

### Database Changes

List:

* schema updates
* indexes
* migration changes

### Deployment Changes

List:

* runtime changes
* Redis integration
* monitoring additions

### Remaining Risks

List anything that still requires manual review.

### Production Readiness Score

Give:

* Previous score
* New score (Must be > 80/100 for production level)
* Justification

Do not stop after fixing the first issue.

Continue until every critical, high, and medium severity issue has either:

* been fixed
* been verified as a false positive
* been documented with justification.

The goal is a production-grade Flask application suitable for real users, real traffic, and cloud deployment.