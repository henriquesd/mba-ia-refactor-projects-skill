# Phase 3 output — Project 1: code-smells-project

Output of the `refactor-arch` skill after answering `y` to the Phase 2 confirmation. The skill booted the app and called every endpoint before and after the refactor.

```
================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
code-smells-project/
├── app.py                         # thin launcher: python app.py
├── .env.example
├── requirements.txt               # unchanged, no new deps
└── src/
    ├── app.py                     # create_app() composition root
    ├── errors.py                  # ValidationError, NotFoundError, ...
    ├── config/settings.py
    ├── database/connection.py     # connect, transaction, schema, seed, password upgrade
    ├── database/session.py        # one connection per request (flask.g)
    ├── models/                    # produto, usuario, pedido, relatorio, admin
    ├── controllers/               # produto, usuario, pedido, relatorio, sistema, admin, validators
    ├── views/routes.py            # URL → controller only
    ├── middlewares/               # error_handler, auth (X-Admin-Token)
    └── services/                  # notification_service, token_service

## Findings addressed
#1  SQL injection → all queries use ? placeholders; busca builds SQL from fixed pieces
#2  Admin endpoints → need X-Admin-Token = ADMIN_TOKEN (off if unset); /admin/query = one SELECT on a read-only connection
#3  Hardcoded secrets → SECRET_KEY from env (random per boot if missing). LEFT OPEN: demo seed passwords stay (dev fixtures, stored hashed, give no admin power)
#4  Data exposure → user allow-list (no senha); /health has no secret/db_path/debug; generic 500 message
#5  Plaintext passwords → werkzeug scrypt hash; old plaintext DBs upgraded at boot
#6  God files → split by layer and domain; old controllers.py/models.py/database.py deleted
#7  Fat controllers → controllers ≤ ~8 lines; notifications in a service; health SQL moved to models
#8  Non-atomic order → BEGIN IMMEDIATE transaction + rollback; duplicate items counted together. itens_pedido kept on product delete on purpose (order history)
#9  Global connection → per-request connection, closed on teardown
#10 Tight coupling → controllers pass db into models; app factory wires everything
#11 Insecure runtime → debug off, host 127.0.0.1, CORS configurable, ambiente from env
#12 No token → login returns a signed itsdangerous token
#13 N+1 → one JOIN for orders; one GROUP BY for the report
#14 Duplication → one serializer per model, one validator per resource
#15 Validation → types, quantity > 0, null bodies, bad filters → 400; missing order → 404
#16 Error handling → central handler; no try/except in controllers
#17 print → logging; no emails in logs
#18 Magic values → named constants (categories, statuses, discount tiers, name limits)
#19 Naming → cursor2/3 gone; id → produto_id/usuario_id
#20 Dead code → unused imports and SELECT 1 removed
#21 Verbose conditional → removed

## Intentional contract changes
- GET /usuarios, /usuarios/<id>: no more "senha" field
- GET /health: no more secret_key, db_path, debug
- POST /login: new "token" key; SQL-injection login now 401
- /admin/*: 403 without a valid X-Admin-Token; /admin/query rejects non-SELECT (400)
- Error bodies always include "sucesso": false; unknown URLs return JSON 404
- New 400s for bad input that used to give a 500 or be accepted (string price, negative quantity, bad category on PUT, ...)
- PUT /pedidos/<id>/status on a missing order: 404 (was 200)
- Default host 127.0.0.1 (was 0.0.0.0); set HOST=0.0.0.0 to expose. Port is still 5000

## Validation
  ✓ Application boots without errors (python app.py)
  ✓ 31/31 baseline calls match (19 routes); the only diffs are the changes listed above
  ✓ Order/report values match the baseline exactly
  ✓ Zero catalog anti-patterns remaining (except the demo seed passwords in #3, kept on purpose)
================================
```

_generated with AI_
