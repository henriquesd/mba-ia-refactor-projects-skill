# Phase 3 output — Project 3: task-manager-api

Output of the `refactor-arch` skill after answering `y` to the Phase 2 confirmation. The skill booted the app and called every endpoint before and after the refactor.

```
================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
task-manager-api/
├── app.py                    thin launcher (python app.py, port 5000)
├── application.py            create_app(): wires config, db, services, routes, errors
├── database.py               db, transaction(), CrudMixin
├── seed.py                   uses create_app()
├── .env.example
├── config/settings.py        the only file that reads env vars
├── models/                   task.py, user.py, category.py: rules, validation, queries
├── controllers/              task, user, category, report, system (+ json_body helper)
├── routes/                   thin blueprints (+ category_routes.py, system_routes.py)
├── middlewares/              error_handler.py, auth.py
├── services/                 auth_service.py (signed tokens), notification_service.py
└── utils/                    errors.py, dates.py   (helpers.py deleted)

## Findings addressed
- #1 Hardcoded secrets → moved to env vars. SECRET_KEY is random per boot when not set.
- #2 Password in responses → `to_dict` is now an allow-list with no password field.
- #3 MD5 → werkzeug scrypt hashes.
- #4 Anyone could be admin → setting a role other than `user` now needs an admin token.
- #5 Fat routes → routes only route. Controllers handle the request flow, models hold the rules.
- #6 Fake token → signed token that expires (itsdangerous).
- #7 Debug + 0.0.0.0 → default is now debug off on 127.0.0.1. CORS is set by config.
- #8 No composition root → `create_app()`. SMTP settings are injected from config.
- #9 Global list → removed.
- #10 Orphan categories → **my audit was wrong here.** The ORM already cleared `category_id`, which the baseline proved. I kept an explicit cleanup anyway.
- #11 N+1 queries → joinedload plus GROUP BY counts.
- #12 Duplicated logic → one `is_overdue`, one validator, one serializer per model.
- #13 Deprecated APIs → `utcnow()` helper and `db.session.get` / `select()`. No warnings, checked with warnings treated as errors.
- #14 Validation → bad priority, color, body or query value now gives 400, not 500.
- #15 Error handling → one central JSON error handler. No bare `except`.
- #16 print → `logging`.
- #17–#20 → named constants, clearer names, dead code removed (2 unused deps too), conditionals flattened.

Left open:
- The other endpoints still have no login check. Adding one would break every client.
- The minimum password length is still 4, because the seed data uses `1234`.

## Intentional contract changes
- `password` is removed from every user response.
- `/login` returns a real signed token, not `fake-jwt-token-<id>`.
- `role` ≠ `user` on POST/PUT `/users` needs an admin bearer token (401 without one, 403 if not admin).
- Bad input now gets a 400 JSON error instead of a 500 or 415 HTML page.
- New validation: category color must be `#RRGGBB`; user name and `active` are checked on update.
- The server binds to 127.0.0.1 with debug off by default. Set `HOST=0.0.0.0` to expose it.
- **Old DBs have MD5 hashes, so run `python seed.py` again.**

## Validation
  ✓ Application boots without errors (`python app.py`)
  ✓ 22/22 endpoints respond (38 calls: 28 identical, 10 differ only by the changes above)
  ✓ Zero catalog anti-patterns remaining (apart from the 2 open items above)
================================
```

_generated with AI_
