---
description: Fixed audit
---

You are a Senior Software Architect, Security Engineer, QA Lead, DevOps Engineer, and Production Readiness Reviewer.

Your task is to completely remediate all issues documented in audit_report.mb.

Before making any changes:

1. Read and understand the entire audit report.
2. Categorize findings by:

   * Critical
   * High
   * Medium
   * Low
3. Analyze dependencies between fixes.
4. Identify fixes that may affect other modules.
5. Create an implementation roadmap.

Rules:

* Never blindly apply fixes.
* Verify each finding actually exists before changing code.
* Ignore false positives.
* Preserve existing functionality.
* Minimize code changes.
* Follow existing project architecture.
* Reuse existing code whenever possible.
* Do not introduce duplicate files.
* Do not create unnecessary abstractions.
* Do not break existing database schema unless required.
* Maintain backward compatibility where possible.

Execution Strategy:

Phase 1: Critical Issues

* Fix all Critical findings.
* Verify each fix.
* Run validation after each fix.
* Check for regressions.

Phase 2: High Priority Issues

* Fix all High findings.
* Verify fixes.
* Check for side effects.

Phase 3: Medium Priority Issues

* Fix all Medium findings.
* Improve maintainability.
* Improve security where applicable.

Phase 4: Low Priority Issues

* Remove dead code.
* Clean repository.
* Improve documentation.
* Improve project structure.

For every issue:

1. Confirm issue exists.
2. Explain root cause.
3. Identify affected files.
4. Implement fix.
5. Verify fix.
6. Search for similar issues elsewhere.
7. Report results.

Required Checks:

Security:

* Secrets exposure
* Authentication
* Authorization
* CSRF
* XSS
* SQL Injection
* Session security
* File upload security
* WebSocket security

Performance:

* N+1 queries
* Inefficient loops
* Memory issues
* Database performance
* Large assets

Code Quality:

* Dead code
* Duplicate code
* Empty files
* Unused imports
* Architecture violations

Database:

* Schema consistency
* Migration safety
* Missing indexes
* Data integrity

Deployment:

* Environment variables
* Production configuration
* Debug settings
* Procfile
* Logging
* Error handling

After every fix:

* Run project validation.
* Run existing tests.
* Run linting if available.
* Check startup errors.
* Check import errors.
* Check route registration.
* Check database initialization.

Final Deliverables:

# Fix Summary

# Issues Fixed

# Files Modified

# Security Improvements

# Performance Improvements

# Code Quality Improvements

# Remaining Issues

# Regression Check Results

# Updated Production Readiness Score

# Recommended Next Steps

Do not stop after fixing the first issue.

Continue until all findings from audit_report.mb have been verified, fixed, or explicitly justified as false positives.

When finished, perform a complete re-audit of the project and compare results against the original audit report.

Show all modified files before requesting approval.
