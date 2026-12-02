# Audit report — Project 3: task-manager-api

Output of the `refactor-arch` skill (Phases 1 and 2), run with `claude "/refactor-arch"` on the original code of `task-manager-api/`. This is the re-run after the skill was strengthened to guard the whole account route (catalog AP-05, playbook PB-05b, SKILL.md Phase 3). Screenshots: `prints/p3-fase1.png`, `prints/p3-fase2-a.png` … `prints/p3-fase2-d.png`.

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python (3.12 runtime detected)
Framework:     Flask 3.0.0
Dependencies:  flask 3.0.0, flask-sqlalchemy 3.1.1, flask-cors 4.0.0, marshmallow 3.20.1, requests 2.31.0, python-dotenv 1.0.0
Database:      SQLite (sqlite:///tasks.db) via Flask-SQLAlchemy ORM
Domain:        Task Manager API — tasks assigned to users, grouped by category, with reports (Task, User, Category)
Architecture:  Partially layered — fat routes, missing controller/config layers (routes/ hold validation + rules + DB + serialization)
Entry point:   app.py (python app.py, port 5000)
Source files:  15 files analyzed | ~1158 lines of code
DB tables:     tasks, users, categories
Endpoints:     22 routes
================================

Endpoints: GET /, GET /health (app.py:22-28) · GET|POST /tasks, GET|PUT|DELETE /tasks/<id>, GET /tasks/search, GET /tasks/stats (task_routes.py:11-274) · GET|POST /users, GET|PUT|DELETE /users/<id>, GET /users/<id>/tasks, POST /login (user_routes.py:10-186) · GET /reports/summary, GET /reports/user/<id>, GET|POST /categories, PUT|DELETE /categories/<id> (report_routes.py:12-212).

================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0 (SQLite via Flask-SQLAlchemy 3.1.1)
Files:   15 analyzed | ~1158 lines of code
Date:    2026-12-02

## Summary
CRITICAL: 4 | HIGH: 6 | MEDIUM: 6 | LOW: 4

## Findings

### #1 [CRITICAL] Unprotected account routes / privilege escalation (AP-05)
File: routes/user_routes.py:92-132, routes/user_routes.py:134-151, routes/user_routes.py:52, routes/user_routes.py:71-78
Description: PUT /users/<id> changes email, password, role, active with no auth; DELETE /users/<id> is open; POST /users accepts "role": "admin" from anyone.
Impact: Anonymous caller resets the admin's email+password, logs in as admin, or self-registers as admin.
Recommendation: Guard whole route: 401 without token → 403 if not owner/admin → only admins set role/active (PB-05).

### #2 [CRITICAL] Password hash exposed in responses (AP-04)
File: models/user.py:16-25, routes/user_routes.py:33, routes/user_routes.py:85, routes/user_routes.py:129, routes/user_routes.py:209
Description: User.to_dict() returns 'password': self.password; used by GET /users/<id>, POST/PUT /users, POST /login.
Impact: Every caller gets the (MD5) hash → offline cracking.
Recommendation: Allow-list serialization without password (PB-04).

### #3 [CRITICAL] Insecure password storage — MD5 (AP-06)
File: models/user.py:29, models/user.py:32
Description: hashlib.md5(pwd.encode()).hexdigest(), unsalted.
Impact: Hashes cracked in seconds with rainbow tables.
Recommendation: werkzeug.security generate/check_password_hash (PB-06).

### #4 [CRITICAL] Hardcoded secrets (AP-01)
File: app.py:13, services/notification_service.py:9-10
Description: SECRET_KEY = 'super-secret-key-123'; email_password = 'senha123'.
Impact: Anyone with the repo can forge signed data / use the mailbox.
Recommendation: Config module reading env vars; random dev secret at boot (PB-01).

### #5 [HIGH] Fake authentication token (AP-12)
File: routes/user_routes.py:210
Description: 'token': 'fake-jwt-token-' + str(user.id) — predictable, never verified.
Impact: No real auth exists; any token is guessable.
Recommendation: Signed, expiring token (itsdangerous, ships with Flask) + auth middleware (PB-06).

### #6 [HIGH] Fat routes, no controller layer (AP-07)
File: routes/task_routes.py:11-63, routes/task_routes.py:85-154, routes/task_routes.py:156-223, routes/task_routes.py:273-299, routes/report_routes.py:12-101, routes/report_routes.py:103-155, routes/user_routes.py:42-90, routes/user_routes.py:92-132
Description: Handlers do validation, rules (overdue, stats), DB session work and JSON formatting; categories live in report_routes.
Impact: Untestable, logic copy-pasted between handlers.
Recommendation: Thin routes → controllers → models/services (PB-07).

### #7 [HIGH] Insecure runtime config (AP-11)
File: app.py:34, app.py:15
Description: app.run(debug=True, host='0.0.0.0'); CORS(app) open to all origins.
Impact: Werkzeug debugger (remote code exec) reachable on the network.
Recommendation: Debug/host/CORS from config, safe defaults (PB-01).

### #8 [HIGH] Orphaned tasks when a category is deleted (AP-10)
File: routes/report_routes.py:211-223
Description: Category deleted while tasks still point to its category_id (SQLite FKs not enforced).
Impact: Tasks reference a non-existent category.
Recommendation: Null out task.category_id in the same transaction (PB-09).

### #9 [HIGH] Integration client built with literal settings (AP-08)
File: services/notification_service.py:7-10, services/notification_service.py:15
Description: SMTP host/port/user/password hardcoded; smtplib.SMTP created inside the method.
Impact: Can't configure or test without hitting Gmail.
Recommendation: Settings from config, injected (PB-08).

### #10 [HIGH] Global mutable in-memory storage (AP-09)
File: services/notification_service.py:6, services/notification_service.py:31-36
Description: self.notifications = [] used as storage.
Impact: Lost on restart, not shared across workers.
Recommendation: Remove (service is unused, see #20) (PB-08).

### #11 [MEDIUM] N+1 queries (AP-13)
File: routes/task_routes.py:41-57, routes/user_routes.py:22, routes/report_routes.py:53-68, routes/report_routes.py:159-164, routes/report_routes.py:15-28, routes/task_routes.py:275-279
Description: User/Category .get() per task; len(u.tasks) per user; one query per user/category; one COUNT per status and per priority.
Impact: Queries grow with rows; slow lists/reports.
Recommendation: Eager load + GROUP BY (PB-10).

### #12 [MEDIUM] Duplicated logic (AP-14)
File: routes/task_routes.py:30-39, routes/task_routes.py:71-80, routes/task_routes.py:283-287, routes/user_routes.py:171-180, routes/report_routes.py:33-43, routes/report_routes.py:132-135, routes/task_routes.py:17-28, routes/user_routes.py:162-169, routes/task_routes.py:96-114, routes/task_routes.py:166-184, routes/user_routes.py:61, routes/user_routes.py:106
Description: Overdue check copy-pasted 6× though Task.is_overdue() exists (models/task.py:50); task dict built by hand; task & email validation repeated.
Impact: Rules drift apart.
Recommendation: One method per rule in the model, reused (PB-11).

### #13 [MEDIUM] Deprecated APIs (AP-15)
File: see Deprecated APIs table
Description: datetime.utcnow() (deprecated in Python 3.12) and Model.query.get() (legacy in SQLAlchemy 2.x).
Impact: DeprecationWarning / LegacyAPIWarning, removal in future versions.
Recommendation: datetime.now(timezone.utc) helper, db.session.get() (PB-12).

### #14 [MEDIUM] Missing / inconsistent validation (AP-16)
File: routes/task_routes.py:113, routes/task_routes.py:182, routes/task_routes.py:261, routes/task_routes.py:264, routes/report_routes.py:196-197, routes/user_routes.py:102-103, routes/user_routes.py:124-125
Description: priority "high" < 1 → TypeError 500; ?priority=abc → ValueError 500; PUT /categories with no body → AttributeError 500; user name/active never type-checked.
Impact: Bad input gives 500 instead of 400.
Recommendation: One validator per resource (PB-13).

### #15 [MEDIUM] Scattered error handling / bare except (AP-17)
File: routes/task_routes.py:62, routes/task_routes.py:137, routes/task_routes.py:204, routes/task_routes.py:236, routes/user_routes.py:130, routes/user_routes.py:149, routes/report_routes.py:186, routes/report_routes.py:207, routes/report_routes.py:221, utils/helpers.py:46, utils/helpers.py:49, utils/helpers.py:88
Description: Bare except: in every handler, each with its own error JSON; no app-level error handler.
Impact: Hides real bugs; inconsistent errors.
Recommendation: Domain exceptions + central error middleware (PB-14).

### #16 [MEDIUM] print used as logging (AP-19)
File: routes/task_routes.py:149, routes/task_routes.py:153, routes/task_routes.py:219, routes/task_routes.py:234, routes/user_routes.py:83, routes/user_routes.py:89, routes/user_routes.py:147, services/notification_service.py:21, services/notification_service.py:24, utils/helpers.py:39-41
Description: print(f"Task criada: ...") etc.
Impact: No levels, no routing of logs.
Recommendation: logging module (PB-14).

### #17 [LOW] Magic numbers / strings (AP-20)
File: routes/task_routes.py:96, routes/task_routes.py:99, routes/task_routes.py:110, routes/task_routes.py:177, routes/user_routes.py:64, routes/user_routes.py:71, routes/user_routes.py:115, routes/user_routes.py:120, routes/report_routes.py:129
Description: 3/200 title limits, status & role lists, len(password) < 4, priority <= 2 inline (constants exist unused at utils/helpers.py:110-116).
Impact: Changing a rule means hunting literals.
Recommendation: Named constants in the models (PB-16).

### #18 [LOW] Poor naming (AP-21)
File: routes/report_routes.py:24-28, routes/report_routes.py:55, routes/report_routes.py:161
Description: p1…p5, u, t, c.
Impact: Hard to read.
Recommendation: Descriptive names (PB-16).

### #19 [LOW] Verbose conditionals / deep nesting (AP-23)
File: models/task.py:38-60, models/user.py:34-38, routes/task_routes.py:141, routes/task_routes.py:210
Description: if x: return True else: return False; 3-level overdue ifs; type(tags) == list.
Impact: Noise.
Recommendation: Return expressions, isinstance (PB-17).

### #20 [LOW] Dead code / unused imports (AP-22)
File: app.py:7, routes/task_routes.py:7, routes/user_routes.py:6, routes/report_routes.py:7-8, models/task.py:3, models/task.py:38-48, utils/helpers.py:3-7, utils/helpers.py:19-116, services/notification_service.py:1-48, requirements.txt:4-6
Description: os/sys/json/time/hashlib imports unused; format_date/calculate_percentage imported but unused; process_task_data, validators, constants unused; NotificationService never imported; marshmallow/requests/python-dotenv unused.
Impact: Confusing, larger surface.
Recommendation: Delete (PB-17).

## Deprecated APIs
| Location | Deprecated API | Modern replacement |
|---|---|---|
| models/category.py:11, models/task.py:15-16, models/task.py:52, models/user.py:14, routes/task_routes.py:31,72,215,285, routes/user_routes.py:172, routes/report_routes.py:35,42,45,71,133, services/notification_service.py:35, utils/helpers.py:38, seed.py:66-74 | `datetime.utcnow()` | `datetime.now(timezone.utc)` |
| routes/task_routes.py:42,51,67,117,122,158,188,195,227, routes/user_routes.py:29,94,136,155, routes/report_routes.py:105,192,213 | `Model.query.get(id)` | `db.session.get(Model, id)` |

## Architecture Notes
- Current: Partially layered — fat routes, missing controller/config layers
- Target: config/ + models/ (rules+data) + controllers/ + routes/ (thin blueprints) + middlewares/ (auth, errors) + composition root

================================
Total: 20 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

_generated with AI_
