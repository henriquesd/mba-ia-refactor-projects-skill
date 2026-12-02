# Phase 3 output — Project 3: task-manager-api

Output of the `refactor-arch` skill after answering `y` to the Phase 2 confirmation, on the re-run with the strengthened skill. The skill booted the app, called every endpoint before and after the refactor, and attacked the security fixes. Screenshots: `prints/p3-fase3-a.png`, `prints/p3-fase3-b.png`.

```
================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
task-manager-api/
├── app.py                launcher (python app.py)
├── application.py        composition root: create_app()
├── config/settings.py    env vars + safe defaults (.env.example)
├── database.py           db + transaction()
├── models/               task.py, user.py, category.py (rules + queries + safe to_dict)
├── controllers/          task, user, category, report, system (+ json_body helper)
├── routes/               task, user, category, report, system (thin blueprints)
├── middlewares/          auth.py (Bearer token guards), error_handler.py
├── services/auth_service.py   signed, expiring tokens (itsdangerous)
├── utils/                dates.py (utcnow), errors.py (domain errors)
└── seed.py

## Findings addressed
#1  Unprotected account routes → whole-route guard: 401 → 403 (owner/admin) → only admins set role/active; sign-up with role≠user needs admin
#2  Password hash exposed → allow-list User.to_dict(), no password
#3  MD5 passwords → werkzeug generate/check_password_hash
#4  Hardcoded secrets → config/settings.py from env; random SECRET_KEY per boot if unset; SMTP password removed
#5  Fake token → signed, expiring token + auth middleware
#6  Fat routes → routes only route; controllers run the flow; models hold rules + data
#7  debug/0.0.0.0/open CORS → FLASK_DEBUG/HOST/CORS_ORIGINS from config (debug off, 127.0.0.1 by default)
#8  Orphaned tasks on category delete → tasks set to category_id=NULL in the same transaction
#9  SMTP client with literal settings → removed (service was never used)
#10 In-memory notifications list → removed with the unused service
#11 N+1 → joinedload + GROUP BY counts (status, priority, user, category)
#12 Duplicated logic → Task.is_overdue, Task.clean, User.validate_* reused everywhere
#13 Deprecated APIs → utils.dates.utcnow(), db.session.get(), 2.0-style select()
#14 Validation → one validator per resource; bad types give 400, not 500
#15 Bare excepts → domain errors + central error handler
#16 print → logging
#17 Magic values → named constants in models
#18 Naming → p1…p5, u/t/c replaced
#19 Verbose conditionals → expressions, isinstance
#20 Dead code → helpers.py, notification_service.py, unused imports and marshmallow/requests deps removed

## Intentional contract changes
- password no longer in any user response (security)
- login "token" is now a signed token, not "fake-jwt-token-<id>" (security)
- PUT/DELETE /users/<id> need "Authorization: Bearer <token>": 401 without, 403 for another user (security)
- PUT /users/<id>: non-admins get 403 when sending role/active (security)
- POST /users with role ≠ "user": 401 without token, 403 for non-admins (security)
- Bad input (priority "high", ?priority=abc, empty body) → 400 JSON instead of 500 / HTML (correctness)
- Unknown routes/405 now return JSON {"error": ...} (consistency)
- DELETE /categories/<id> sets its tasks' category_id to null (correctness)
- Default host is 127.0.0.1 and debug is off; set HOST=0.0.0.0 / FLASK_DEBUG=true to get the old behavior (security)
- Existing MD5 passwords no longer work → run python seed.py again

## Validation
  ✓ Application boots without errors (python app.py), no tracebacks, no deprecation warnings
  ✓ 22/22 endpoints respond as in the baseline (29 calls; 5 differences, all listed above)
  ✓ Response values match the original on a fresh seed (stats, reports, categories, users, search)
  ✓ Attacks: 25/25 blocked or allowed as expected (anonymous admin takeover via PUT /users/1 → 401)
  ✓ Zero catalog anti-patterns remaining
================================
```

_generated with AI_
