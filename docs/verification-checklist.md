# Final Verification Checklist

## Setup and Boot
- Install dependencies from requirements.txt.
- Run init_db.py once.
- Start app with run.py and verify all blueprints load without import errors.

## Authentication and First-Login Security
- Log in with a seeded student account using lowercase/uppercase mixed email and verify app-level normalization accepts it.
- Confirm session.permanent is enabled after login.
- Confirm before_request intercept redirects authenticated users with must_change_password=true to change password.
- Verify dynamic route allowance works for auth.change_password, auth.logout, auth.login, and static files.

## Authorization
- Confirm non-authenticated users are redirected for protected routes.
- Confirm non-admin users receive HTTP 403 for admin routes.
- Confirm admin cannot self-delete.
- Confirm admin cannot edit soft-deleted students.

## Student Directory and Profiles
- Confirm directory excludes is_deleted=true students.
- Confirm per_page is clamped to <=100.
- Confirm JSON skills search is performed in Python memory against parsed dictionaries.
- Confirm profile detail route returns 404 for soft-deleted students.

## Update Request Workflow
- Submit profile update request and confirm only allowed fields are included.
- Attempt second pending request and confirm concurrency block triggers.
- Approve request with valid JSON and verify student data updates.
- Test malformed JSON and confirm approval path fails safely.
- Confirm unknown keys are dropped by schema validation.
- Confirm transaction rollback occurs on forced approval error.
- Confirm reject path catches IntegrityError and rolls back.

## Upload and Path Traversal Safety
- Upload valid image and verify UUID-prefixed filename is stored.
- Upload file with allowed extension but wrong MIME and verify rejection.
- Verify save path enforcement uses os.path.commonpath guard.
- Delete event/memory assets and verify deletion uses abspath + commonpath + exists checks.

## Memories and Events
- Confirm memories gallery excludes records uploaded by users tied to soft-deleted students.
- Confirm events create/edit convert incoming datetime to UTC before save.
- Confirm events list/detail display dates via Flask-Moment on templates.

## Errors and Logging
- Request unknown route and confirm 404 page with HTTP 404 status.
- Access forbidden route and confirm 403 page with HTTP 403 status.
- Force server error and confirm 500 page with HTTP 500 status and DB session rollback.
- Confirm basic logging emits startup/runtime messages at configured LOG_LEVEL.
