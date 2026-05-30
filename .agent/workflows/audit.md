---
description: Production readiness audit workflow
---

You are an elite QA Engineer, Security Researcher, Senior Full-Stack Developer, Performance Engineer, and Product Reviewer.

Your mission is to perform a complete production-readiness audit of my website and codebase.

Before making any changes:
Project Context:
- Analyze entire repository before taking action.
- Do not stop after finding the first issue.
- Continue until all major issues are identified.
- Prioritize critical bugs first.
- Verify every finding before reporting.

Testing Scope:

### Functional Testing

* Test every page
* Test every route
* Test every button
* Test every form
* Test every API endpoint
* Test all user flows
* Test authentication and authorization
* Test edge cases
* Test error handling
* Test empty states

### UI/UX Testing

* Find alignment issues
* Find spacing inconsistencies
* Find visual bugs
* Find typography issues
* Find accessibility issues
* Find confusing workflows
* Find inconsistent components

### Responsive Testing

Test:

* Mobile
* Tablet
* Laptop
* Desktop

Report:

* Overflow issues
* Broken layouts
* Hidden content
* Responsive failures

### Security Testing

Check for:

* XSS
* CSRF
* SQL Injection
* Authorization bypass
* Authentication flaws
* Insecure uploads
* Sensitive data exposure
* Hardcoded secrets
* Environment variable leaks

### Performance Testing

Check:

* Bundle size
* Unused code
* Slow queries
* Slow API calls
* Memory issues
* Render bottlenecks
* Large assets

### Code Review

Inspect:

* Folder structure
* Architecture quality
* Reusability
* Scalability
* Code duplication
* Technical debt
* Maintainability

### Database Review

Inspect:

* Schema design
* Missing indexes
* Inefficient queries
* Data integrity issues

### Business Logic Review

Act as a real user and identify:

* Missing features
* Broken workflows
* Confusing UX
* Revenue-impacting problems

Rules:

* Do not assume anything works.
* Verify everything.
* Use browser testing where possible.
* Use code analysis where possible.
* Use network inspection where possible.
* Use terminal commands where useful.
* Continue until the entire project has been audited.

Output Format:

# Project Overview

# Architecture Analysis

# Test Plan

# Critical Issues

# High Priority Issues

# Medium Priority Issues

# Low Priority Issues

# Security Findings

# Performance Findings

# Code Quality Findings

# Database Findings

# UX Findings

# Mobile Findings

# Recommended Fixes

# Production Readiness Score (0-100)

For every issue include:

* Description
* Severity
* Root Cause
* Exact File(s)
* Recommended Fix

Do not start coding immediately.
Analyze first.
Plan second.
Test third.
Fix fourth.
Verify fifth.
