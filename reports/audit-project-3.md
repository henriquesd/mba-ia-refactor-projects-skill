# Audit report — Project 3: task-manager-api

Output of the `refactor-arch` skill (Phases 1 and 2), run with `claude "/refactor-arch"` on the original code of `task-manager-api/`.

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python 3.12 (local interpreter 3.12.10)
Framework:     Flask 3.0.0
Dependencies:  flask-sqlalchemy 3.1.1, flask-cors 4.0.0, marshmallow 3.20.1 (unused), requests 2.31.0 (unused), python-dotenv 1.0.0 (unused)
Database:      SQLite (`sqlite:///tasks.db`) via Flask-SQLAlchemy ORM
Domain:        Task Manager API (Task, User, Category)
Architecture:  Partially layered: routes do all the work, there is no controller or config layer, and categories live in report_routes
Entry point:   app.py (`python seed.py && python app.py`, port 5000)
Source files:  15 files analyzed | ~1158 lines of code
DB tables:     tasks, users, categories
Endpoints:     22 routes
================================

================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python 3.12 + Flask 3.0.0 (SQLite / Flask-SQLAlchemy 3.1.1)
Files:   15 analyzed | ~1158 lines of code
Date:    2026-11-28

## Summary
CRITICAL: 4 | HIGH: 6 | MEDIUM: 6 | LOW: 4

## Findings

### #1 [CRITICAL] Hardcoded credentials / secrets (AP-01)
File: app.py:13, services/notification_service.py:7-10
Description: `SECRET_KEY = 'super-secret-key-123'` and SMTP login `'taskmanager@gmail.com'` / `'senha123'` are written straight into the code.
Impact: Anyone who can read the repo has the signing key and the email password.
Recommendation: Add a config module that reads environment variables. In dev, use a random SECRET_KEY made at boot. Never hardcode SMTP credentials (PB-01).

### #2 [CRITICAL] Sensitive data exposure, password hash in responses (AP-04)
File: models/user.py:21, routes/user_routes.py:33, routes/user_routes.py:85, routes/user_routes.py:129, routes/user_routes.py:209
Description: `User.to_dict()` includes `'password': self.password`. That dict is returned by GET/POST/PUT `/users` and by `/login`.
Impact: Every client gets the MD5 hash, and MD5 can be cracked almost instantly.
Recommendation: Serialize users from an allow-list that has no `password` (PB-04).

### #3 [CRITICAL] Insecure password storage, unsalted MD5 (AP-06)
File: models/user.py:27-32
Description: `hashlib.md5(pwd.encode()).hexdigest()` is used to store and to check passwords.
Impact: A leaked DB gives up the passwords through rainbow tables.
Recommendation: Use `werkzeug.security.generate_password_hash` / `check_password_hash`. Werkzeug already ships with Flask (PB-06).

### #4 [CRITICAL] Unprotected privilege assignment, anyone can become admin (AP-05)
File: routes/user_routes.py:52, routes/user_routes.py:71-72, routes/user_routes.py:119-122
Description: POST `/users` and PUT `/users/<id>` accept `role: "admin"` from any caller, with no auth check.
Impact: Privilege escalation. Anyone can create an admin account.
Recommendation: Setting `role` to anything other than `user` needs a valid admin bearer token (signed token from #6). Otherwise return 403 (PB-05).

### #5 [HIGH] Fat routes, no controller layer (AP-07)
File: routes/task_routes.py:11-299, routes/user_routes.py:10-211, routes/report_routes.py:12-155, routes/report_routes.py:157-223
Description: Route functions parse requests, validate, apply business rules (overdue, stats, completion rate), call the ORM session and build responses. `create_task` alone is 70 lines. Category CRUD sits inside `report_routes.py`.
Impact: Logic can't be tested or reused without HTTP, and domains are mixed together.
Recommendation: Thin blueprints call controllers. Controllers call models and services. Rules move into the models. Categories get their own route and controller (PB-07).

### #6 [HIGH] Fake authentication token (AP-12)
File: routes/user_routes.py:210
Description: `'token': 'fake-jwt-token-' + str(user.id)`.
Impact: Anyone can guess any user's token.
Recommendation: Use a signed, expiring token (`itsdangerous.URLSafeTimedSerializer`, ships with Flask) keyed by SECRET_KEY (PB-06).

### #7 [HIGH] Insecure runtime configuration (AP-11)
File: app.py:34, app.py:15
Description: `app.run(debug=True, host='0.0.0.0')` is hardcoded, and `CORS(app)` is open to `*` with no setting to change it.
Impact: The Werkzeug debugger runs on every network interface, which allows remote code execution.
Recommendation: Read DEBUG, HOST, PORT and CORS_ORIGINS from config, with safe defaults (debug off, 127.0.0.1) (PB-01).

### #8 [HIGH] Tight coupling, no composition root (AP-08)
File: app.py:9-31, services/notification_service.py:5-10, services/notification_service.py:15
Description: The app is built at import time, with no factory. `create_all()` runs at import (:30-31). NotificationService hardcodes its own SMTP settings.
Impact: You can't build a test app or swap config. Importing `app` has side effects.
Recommendation: `create_app(config)` factory. The SMTP service gets its settings injected from config (PB-08).

### #9 [HIGH] Global mutable state (AP-09)
File: services/notification_service.py:6, services/notification_service.py:31-36
Description: `self.notifications = []` is used as in-memory storage.
Impact: It is lost on restart, not shared between workers, and grows forever.
Recommendation: Remove the in-memory store. The service only sends (PB-08).

### #10 [HIGH] Orphaned data on category delete (AP-10)
File: routes/report_routes.py:211-223
Description: Deleting a category leaves `tasks.category_id` pointing at a row that no longer exists. SQLite does not enforce FKs by default.
Impact: Tasks keep dangling references, and `category_name` lookups silently break.
Recommendation: In the same transaction, set `category_id = NULL` on the affected tasks (PB-09).

### #11 [MEDIUM] N+1 queries (AP-13)
File: routes/task_routes.py:41-57, routes/task_routes.py:275-279, routes/user_routes.py:22, routes/report_routes.py:19-28, routes/report_routes.py:53-56, routes/report_routes.py:163
Description: There is a `User.query.get`/`Category.query.get` for every task, `len(u.tasks)` for every user, one COUNT per status and per priority, and one task query per user and per category.
Impact: The number of queries grows with the size of the data.
Recommendation: Eager loading, plus `GROUP BY` aggregates (PB-10).

### #12 [MEDIUM] Duplicated logic (AP-14)
File: routes/task_routes.py:30-39, routes/task_routes.py:71-80, routes/task_routes.py:283-287, routes/user_routes.py:171-180, routes/report_routes.py:34-36, routes/report_routes.py:132-135, routes/task_routes.py:17-28, routes/task_routes.py:92-114, routes/task_routes.py:166-184, routes/user_routes.py:61, routes/user_routes.py:106
Description: The overdue rule is copied 6 times even though `Task.is_overdue()` exists (models/task.py:50). The task→dict mapping repeats `to_dict`. Task validation is written twice, while `process_task_data` exists in utils/helpers.py:57. The email regex is duplicated even though `validate_email` exists.
Impact: The rules drift apart (create checks something update doesn't).
Recommendation: One validator and one serializer per resource, living in the model layer (PB-11).

### #13 [MEDIUM] Deprecated APIs (AP-15)
File: see the Deprecated APIs table
Description: `datetime.utcnow()` (deprecated in Python 3.12) and `Model.query.get()` (legacy in SQLAlchemy 2.x).
Impact: Deprecation warnings now, removal later.
Recommendation: `datetime.now(timezone.utc)` (stored naive UTC so the DB format stays the same) and `db.session.get()` (PB-12).

### #14 [MEDIUM] Missing / inconsistent input validation (AP-16)
File: routes/task_routes.py:113, routes/task_routes.py:182, routes/task_routes.py:261, routes/task_routes.py:264, routes/task_routes.py:167, routes/report_routes.py:196-197, routes/report_routes.py:180, routes/report_routes.py:202, routes/user_routes.py:102-103
Description: `priority` is compared without a type check, so a string gives a TypeError and a 500. `int(priority)` in search gives a ValueError and a 500. A PUT category with no body gives an AttributeError and a 500. Color is never validated, even though `is_valid_color` exists. A user name can be set to empty on update.
Impact: Bad input causes 500s and bad data.
Recommendation: One validator per resource, used on every write, returning 400 (PB-13).

### #15 [MEDIUM] Scattered error handling / swallowed exceptions (AP-17)
File: routes/task_routes.py:62, routes/task_routes.py:137, routes/task_routes.py:204, routes/task_routes.py:236, routes/user_routes.py:130, routes/user_routes.py:149, routes/report_routes.py:186, routes/report_routes.py:207, routes/report_routes.py:221, utils/helpers.py:46, utils/helpers.py:48, utils/helpers.py:88
Description: Bare `except:` everywhere, each handler builds its own error JSON, and there is no `@app.errorhandler`.
Impact: Errors get hidden and their shapes don't match.
Recommendation: Domain exceptions plus a central error middleware (PB-14).

### #16 [MEDIUM] print used as logging (AP-19)
File: routes/task_routes.py:149, routes/task_routes.py:153, routes/task_routes.py:219, routes/task_routes.py:234, routes/user_routes.py:83, routes/user_routes.py:89, routes/user_routes.py:147, services/notification_service.py:21, services/notification_service.py:24, utils/helpers.py:39-41
Description: `print(f"Task criada: ...")` and similar.
Impact: No log levels, and the output can't be routed anywhere.
Recommendation: Use the `logging` module (PB-14).

### #17 [LOW] Magic numbers / strings (AP-20)
File: routes/task_routes.py:96, routes/task_routes.py:99, routes/task_routes.py:110, routes/task_routes.py:177, routes/user_routes.py:64, routes/user_routes.py:71, routes/user_routes.py:115, routes/user_routes.py:120, routes/report_routes.py:129
Description: Status and role lists, `3`/`200`/`4` length limits and `priority <= 2` are written inline. The constants in utils/helpers.py:110-116 exist but are never used.
Recommendation: Named constants on the models (PB-16).

### #18 [LOW] Poor naming (AP-21)
File: routes/report_routes.py:24-28, routes/task_routes.py:51, routes/user_routes.py:11
Description: `p1..p5`, `cat`, `u`, `t`.
Recommendation: Use descriptive names (PB-16).

### #19 [LOW] Dead code / unused imports (AP-22)
File: app.py:7, routes/task_routes.py:7, routes/user_routes.py:6, routes/report_routes.py:7-8, models/task.py:3, models/task.py:38-48, utils/helpers.py:3-7, utils/helpers.py:9-116, services/notification_service.py:1-48, requirements.txt:4-6
Description: `os, sys, json, time, hashlib` are imported and never used. `Task.validate_status/priority` and every helper in utils are never called. NotificationService is never wired in. marshmallow, requests and python-dotenv are never imported.
Recommendation: Delete them, or reuse them where it makes sense (PB-17).

### #20 [LOW] Verbose conditionals / deep nesting (AP-23)
File: models/task.py:38-60, models/user.py:34-38, utils/helpers.py:19-23, utils/helpers.py:52-55, routes/task_routes.py:141, routes/task_routes.py:210
Description: `if x: return True else: return False`, a 3-level nested overdue check, and `type(tags) == list`.
Recommendation: Return the expression directly, use guard clauses and `isinstance` (PB-17).

## Deprecated APIs
| Location | Deprecated API | Modern replacement |
|---|---|---|
| models/task.py:15, 16, 52; routes/task_routes.py:31, 72, 215, 285; routes/user_routes.py:172; routes/report_routes.py:35, 42, 45, 71, 133; services/notification_service.py:35; utils/helpers.py:38; seed.py:66, 67, 69, 70, 74 | `datetime.utcnow()` | `datetime.now(timezone.utc)` |
| routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227; routes/user_routes.py:29, 94, 136, 155; routes/report_routes.py:105, 192, 213 | `Model.query.get(id)` | `db.session.get(Model, id)` |

## Architecture Notes
- Current: Partially layered. Routes are fat, and there is no controller or config layer.
- Target: `config/`, `models/` (rules + validation + serialization), `controllers/`, `routes/` (thin blueprints), `middlewares/` (error handler), `services/` (notifications, auth tokens), `create_app()` factory, and `app.py` as a thin launcher.

================================
Total: 20 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

_generated with AI_
