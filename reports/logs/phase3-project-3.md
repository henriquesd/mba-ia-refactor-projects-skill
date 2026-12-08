================================
PHASE 3: REFACTORING COMPLETE
================================
Project: task-manager-api
Date:    2026-12-08

## New Project Structure
```
task-manager-api/
├── app.py                  # thin launcher (python app.py)
├── app_factory.py          # composition root: create_app()
├── database.py
├── seed.py
├── .env.example
├── config/settings.py      # only place that reads env vars
├── models/                 # task.py, user.py, category.py, report.py
├── controllers/            # task, user, category, report, system, common
├── routes/                 # task, user, category, report, system (thin)
├── middlewares/            # auth.py, error_handler.py
├── services/token_service.py
└── utils/                  # errors.py, dates.py
```

## Findings addressed
- #1  AP-05 Unprotected account routes → PUT/DELETE /users/<id>: 401 → owner-or-admin 403 → only admins change role/active; non-"user" role on POST /users needs admin
- #2  AP-04 Password exposure → allow-list User.to_dict(), no password anywhere
- #3  AP-06 MD5 → werkzeug generate/check_password_hash
- #4  AP-01 Hardcoded secrets → env via config/settings.py; random SECRET_KEY per boot if unset; SMTP creds deleted with the dead service
- #5  AP-12 Fake token → signed, expiring itsdangerous token + auth middleware
- #6  AP-11 debug/0.0.0.0/CORS * → debug off, 127.0.0.1, CORS allow-list (localhost:3000 defaults)
- #7  AP-07 Fat routes → routes → controllers → models
- #8  AP-10 Orphaned tasks → category delete clears tasks.category_id in the same transaction
- #9  AP-08 SMTP coupling → service was never used; removed
- #10 AP-09 In-memory notifications list → removed with the service
- #11 AP-13 N+1 → joinedload + GROUP BY counts
- #12 AP-14 Duplication → one Task.is_overdue / overdue_clause, one validator per resource
- #13 AP-15 Deprecated → utils.dates.utcnow(), db.session.get / select()
- #14 AP-16 Validation → typed checks; bad input now 400 instead of 500
- #15 AP-17 Error handling → central error_handler + domain errors, no bare except
- #16 AP-19 print → logging (seed.py keeps print on purpose: it is CLI output)
- #17 AP-22 Dead code → helpers.py, notification_service.py, unused imports, marshmallow/requests removed
- #18 AP-20 Magic numbers → named constants in models
- #19 AP-23 Verbose conditionals → flattened, isinstance
- #20 AP-21 Naming → p1..p5, t, u, c renamed (response keys unchanged)

## Intentional contract changes
- "password" removed from GET /users/<id>, POST /users, PUT /users/<id>, POST /login (security)
- PUT/DELETE /users/<id> need "Authorization: Bearer <token>" (401/403) (security)
- POST /users with role ≠ "user" needs an admin token (security)
- /login "token" is now a signed token, not "fake-jwt-token-<id>" (security)
- Bad input → 400 instead of 500 (priority string, null title, ?priority=abc, empty category PUT); bad color → 400; unknown routes → JSON 404 (correctness)
- Server binds 127.0.0.1 by default (HOST env to change)

## Validation
- ✓ Application boots without errors (python app.py, port 5000)
- ✓ 22/22 endpoints respond as in the baseline (25/25 calls; the only diffs are the removed password keys)
- ✓ 37/37 security, CORS and correctness attacks pass (admin takeover without a token → 401)
- ✓ Zero catalog anti-patterns remaining (seed.py print kept on purpose)

================================

## Follow-up for operators
1. Re-run `python seed.py` once: old MD5 password hashes no longer validate.
2. Set `SECRET_KEY` in any shared environment (see `.env.example`); otherwise tokens reset on every restart.

---
