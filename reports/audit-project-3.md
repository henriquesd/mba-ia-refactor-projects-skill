================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python 3.12 + Flask 3.0.0 (SQLite via Flask-SQLAlchemy 3.1.1 / SQLAlchemy 2.1.10)
Files:   15 analyzed | ~1158 lines of code
Date:    2026-12-08

## Summary
CRITICAL: 4 | HIGH: 6 | MEDIUM: 6 | LOW: 4

## Findings

### #1 [CRITICAL] Unprotected account endpoints and privilege creation (AP-05)
File: routes/user_routes.py:92-132, routes/user_routes.py:134-151, routes/user_routes.py:52, routes/user_routes.py:71-78
Description: PUT /users/<id> and DELETE /users/<id> have no auth at all. Anyone can change any user's email, password, role or active flag, or delete them. POST /users accepts "role": "admin" from an anonymous caller.
Impact: Full account takeover. PUT /users/1 {"email":"x@x.com","password":"hack"} → log in as the seeded admin. Or create a brand-new admin in one call.
Recommendation: Guard the whole route: authenticate (401), then owner-or-admin (403), then only admins change role/active. POST /users may only set a role other than "user" when the caller is an admin (PB-05, PB-05b).

### #2 [CRITICAL] Password hash exposed in responses (AP-04)
File: models/user.py:21, routes/user_routes.py:33, routes/user_routes.py:85, routes/user_routes.py:129, routes/user_routes.py:209
Description: User.to_dict() includes 'password': self.password. It is returned by GET /users/<id>, POST /users, PUT /users/<id> and POST /login.
Impact: Every client sees the hashes. Combined with #3 (unsalted MD5), they can be cracked in seconds.
Recommendation: Allow-list serialization with no password field (PB-04).

### #3 [CRITICAL] Insecure password storage: unsalted MD5 (AP-06)
File: models/user.py:27-32
Description: set_password uses hashlib.md5(pwd.encode()).hexdigest(). check_password compares MD5 strings.
Impact: MD5 is fast and unsalted. Seeded passwords like "1234" fall to rainbow tables at once.
Recommendation: werkzeug.security generate_password_hash / check_password_hash (already ships with Flask) (PB-06).

### #4 [CRITICAL] Hardcoded secrets (AP-01)
File: app.py:13, services/notification_service.py:7-10
Description: SECRET_KEY = 'super-secret-key-123'. SMTP user 'taskmanager@gmail.com' / password 'senha123' are in source.
Impact: Anyone with repo access can sign sessions/tokens and use the mail account. Rotating needs a deploy.
Recommendation: Config module that reads env vars. Random dev SECRET_KEY at boot when not set. SMTP settings from env with no secret default (PB-01).

### #5 [HIGH] Fake, predictable auth token (AP-12)
File: routes/user_routes.py:207-211
Description: Login returns 'token': 'fake-jwt-token-' + str(user.id). Nothing checks tokens anywhere.
Impact: Anyone can forge any user's token. There is no real authentication.
Recommendation: Signed, expiring token (itsdangerous URLSafeTimedSerializer, which ships with Flask) with SECRET_KEY from config, plus an auth middleware (PB-06).

### #6 [HIGH] Insecure runtime configuration (AP-11)
File: app.py:34, app.py:15
Description: app.run(debug=True, host='0.0.0.0', port=5000) is hardcoded. CORS(app) allows every origin (*).
Impact: The Werkzeug debugger is reachable on all network interfaces, which allows remote code execution. Any website can call the API from a browser.
Recommendation: DEBUG/HOST/PORT from config with safe defaults (debug off, 127.0.0.1). CORS restricted to an env-driven list that defaults to localhost dev origins (PB-01).

### #7 [HIGH] Fat routes, missing controller layer (AP-07)
File: routes/task_routes.py:11-63, routes/task_routes.py:85-154, routes/task_routes.py:156-223, routes/task_routes.py:273-299, routes/user_routes.py:42-90, routes/user_routes.py:92-132, routes/report_routes.py:12-101, routes/report_routes.py:103-155
Description: Every blueprint imports db and the models and does parsing, validation, overdue rules, statistics, persistence and JSON formatting inline. summary_report alone is 90 lines.
Impact: Rules can't be tested or reused without HTTP. Changes ripple across files.
Recommendation: Thin routes → controllers (flow) → models/services (rules + queries) (PB-07).

### #8 [HIGH] Orphaned data on category delete (AP-10)
File: routes/report_routes.py:211-223
Description: DELETE /categories/<id> deletes the row and leaves every task's category_id pointing to it. SQLite does not enforce the FK by default.
Impact: Tasks reference a missing category. category_name becomes null and the data drifts.
Recommendation: Null out tasks.category_id and delete the category in one transaction in the model (PB-09).

### #9 [HIGH] Tight coupling: SMTP client built with literal settings (AP-08)
File: services/notification_service.py:5-17
Description: NotificationService hardcodes host/port/credentials and opens smtplib.SMTP itself inside the method.
Impact: It can't be configured per environment or replaced in tests. Any test run would try to reach Gmail.
Recommendation: Settings come from config and are injected by the composition root (PB-08).

### #10 [HIGH] Global mutable in-memory storage (AP-09)
File: services/notification_service.py:6, services/notification_service.py:31-36, services/notification_service.py:43-48
Description: self.notifications = [] is used as a datastore and grows forever.
Impact: Lost on restart, not shared between workers, unbounded memory.
Recommendation: Remove it together with the unused service, or put it behind an injected component (PB-08).

### #11 [MEDIUM] N+1 queries (AP-13)
File: routes/task_routes.py:41-57, routes/user_routes.py:22, routes/report_routes.py:53-68, routes/report_routes.py:159-164, routes/report_routes.py:15-28, routes/task_routes.py:275-281
Description: User.query.get / Category.query.get per task; len(u.tasks) per user; one task query per user; one count per category; 9 separate COUNT queries per status/priority, plus loading all tasks again.
Impact: The number of queries grows with the data. Reports slow down quickly.
Recommendation: Eager loading (joinedload), GROUP BY aggregates (PB-10).

### #12 [MEDIUM] Duplicated logic (AP-14)
File: routes/task_routes.py:30-39, routes/task_routes.py:71-80, routes/task_routes.py:284-287, routes/user_routes.py:171-180, routes/report_routes.py:34-36, routes/report_routes.py:132-135, routes/task_routes.py:17-28, routes/task_routes.py:110, routes/task_routes.py:177, routes/user_routes.py:61, routes/user_routes.py:106
Description: The overdue rule is copied 6 times while Task.is_overdue() exists (models/task.py:50). Task serialization is copied next to Task.to_dict(). The status list and email regex are repeated, while utils/helpers.py:19 and :57 already have validate_email and process_task_data.
Impact: The copies drift apart. For example, the overdue rule changes in one place but not the others.
Recommendation: A single model method or validator for each rule, reused everywhere (PB-11).

### #13 [MEDIUM] Deprecated APIs (AP-15)
File: see Deprecated APIs table below
Description: datetime.utcnow() (deprecated in Python 3.12) and Model.query.get() (legacy in SQLAlchemy 2.x).
Impact: Warnings today, removal later. utcnow returns naive datetimes.
Recommendation: datetime.now(timezone.utc), db.session.get(Model, id) (PB-12).

### #14 [MEDIUM] Missing or inconsistent input validation (AP-16)
File: routes/task_routes.py:113, routes/task_routes.py:167-169, routes/task_routes.py:182, routes/task_routes.py:261, routes/task_routes.py:264, routes/report_routes.py:196-202, routes/report_routes.py:180, routes/user_routes.py:102-103, routes/user_routes.py:124-125
Description: priority is compared without int(), so "priority":"high" causes a TypeError and a 500. "title": null on PUT causes len(None) and a 500. ?priority=abc causes a ValueError and a 500. update_category has no null check on get_json() and no name or color validation (is_valid_color is unused). User name and active are not validated on PUT.
Impact: Bad input gives 500s and corrupt rows instead of 400s.
Recommendation: One validator per resource, used by create and update (PB-13).

### #15 [MEDIUM] Scattered error handling / swallowed exceptions (AP-17)
File: routes/task_routes.py:62-63, routes/task_routes.py:137, routes/task_routes.py:204, routes/task_routes.py:236, routes/user_routes.py:130, routes/user_routes.py:149, routes/report_routes.py:186, routes/report_routes.py:207, routes/report_routes.py:221, utils/helpers.py:46, utils/helpers.py:49, utils/helpers.py:88
Description: Bare except: in many handlers, each returning its own error JSON. GET /tasks swallows every error into "Erro interno". There is no @app.errorhandler.
Impact: Real bugs are hidden. Error responses are inconsistent.
Recommendation: Central error handlers + domain exceptions (PB-14).

### #16 [MEDIUM] print used as logging (AP-19)
File: routes/task_routes.py:149, routes/task_routes.py:153, routes/task_routes.py:219, routes/task_routes.py:234, routes/user_routes.py:83, routes/user_routes.py:89, routes/user_routes.py:147, services/notification_service.py:21, services/notification_service.py:24, utils/helpers.py:39-41
Description: print(f"Task criada: ...") and print(f"ERRO: {str(e)}").
Impact: No log levels, no routing, and exception text goes to stdout.
Recommendation: The logging module (PB-14).

### #17 [LOW] Dead code / unused imports (AP-22)
File: app.py:7, routes/task_routes.py:7, routes/user_routes.py:6, routes/report_routes.py:7-8, models/task.py:3, models/task.py:38-48, utils/helpers.py:3-7, utils/helpers.py:9-116, services/notification_service.py:1-48, models/__init__.py:1-3
Description: os, sys, json, time, hashlib, math are unused. format_date and calculate_percentage are imported but not called. Task.validate_status/validate_priority, almost all of helpers.py, and the whole NotificationService are never used. marshmallow, requests and python-dotenv are declared but never imported.
Impact: Noise. Readers can't tell the real code from the dead code.
Recommendation: Delete it, or wire it in where it replaces a duplicate (PB-17).

### #18 [LOW] Magic numbers / strings (AP-20)
File: routes/task_routes.py:96-114, routes/task_routes.py:167-183, routes/user_routes.py:64, routes/user_routes.py:71, routes/user_routes.py:115, routes/user_routes.py:120, routes/report_routes.py:45, routes/report_routes.py:129, routes/report_routes.py:180
Description: 3, 200, 1..5, 4, <= 2, timedelta(days=7), '#000000', and the status/role lists are inline. The constants in utils/helpers.py:110-116 are ignored.
Impact: Rules are hard to find and change.
Recommendation: Named constants on the models (PB-16).

### #19 [LOW] Verbose conditionals / deep nesting (AP-23)
File: models/task.py:38-60, models/user.py:34-38, utils/helpers.py:21-23, utils/helpers.py:53-55, routes/task_routes.py:141, routes/task_routes.py:210, utils/helpers.py:103
Description: if x: return True else: return False; 3-level nested ifs for overdue; type(tags) == list.
Impact: Harder to read and review.
Recommendation: Return the expression, guard clauses, isinstance (PB-17).

### #20 [LOW] Poor naming (AP-21)
File: routes/report_routes.py:24-28, models/category.py:14, routes/task_routes.py:16, routes/user_routes.py:14, routes/report_routes.py:160
Description: p1..p5, d, t, u, c are used for domain data.
Impact: Small readability cost.
Recommendation: Descriptive names internally. The response keys stay the same (PB-16).

## Deprecated APIs
| Location | Deprecated API | Modern replacement |
|---|---|---|
| models/category.py:11, models/task.py:15-16, models/task.py:52, models/user.py:14, routes/task_routes.py:31, :72, :215, :285, routes/user_routes.py:172, routes/report_routes.py:35, :42, :45, :71, :133, services/notification_service.py:35, utils/helpers.py:38, seed.py:66-74 | datetime.utcnow() (Python 3.12) | datetime.now(timezone.utc) |
| routes/task_routes.py:42, :51, :67, :117, :122, :158, :188, :195, :227, routes/user_routes.py:29, :94, :136, :155, routes/report_routes.py:105, :192, :213 | Model.query.get(id) (SQLAlchemy 2.x LegacyAPIWarning) | db.session.get(Model, id) |

## Architecture Notes
- Current: Partially layered: fat routes, missing controller/config layers
- Target:  config/ + models/ (rules + queries) + controllers/ + routes/ (thin blueprints) + middlewares/ (auth, errors) + composition root app factory; app.py stays a thin launcher

================================
Total: 20 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]

---
