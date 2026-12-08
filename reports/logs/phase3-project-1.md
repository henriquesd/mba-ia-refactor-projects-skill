# Phase 3 Log — code-smells-project

```
================================
PHASE 3: REFACTORING COMPLETE
================================
```

## New Project Structure

```
code-smells-project/
├── app.py                          # thin launcher — python app.py
├── .env.example                    # documented env vars (no real values)
├── README.md
├── requirements.txt                # unchanged: flask==3.1.1, flask-cors==5.0.1
└── src/
    ├── app.py                      # create_app(): settings, CORS, token service, DB init, routes, error handlers
    ├── config/
    │   └── settings.py             # only place reading env vars; safe defaults; random SECRET_KEY if unset
    ├── database/
    │   ├── connection.py           # connect(), schema, transaction() (framework-free)
    │   ├── seed.py                 # seed data (hashed), legacy plaintext → hash migration
    │   └── session.py              # per-request connection in flask.g + teardown
    ├── models/
    │   ├── errors.py               # ValidationError, BusinessRuleError, Unauthorized, Forbidden, NotFound, Conflict
    │   ├── produto.py              # validation, CRUD, soft delete, search (parameterized)
    │   ├── usuario.py              # signup (forced 'cliente'), auth via hash, allow-list serialization
    │   ├── pedido.py               # atomic order creation, JOIN listing, status rules
    │   ├── relatorio.py            # GROUP BY report, discount tiers as constants
    │   └── sistema.py              # health counts, reset (transaction), read-only SELECT
    ├── controllers/
    │   ├── produto_controller.py
    │   ├── usuario_controller.py
    │   ├── pedido_controller.py
    │   ├── relatorio_controller.py
    │   ├── sistema_controller.py
    │   └── admin_controller.py
    ├── views/
    │   └── routes.py               # 19 routes → controllers (same paths/methods)
    ├── middlewares/
    │   ├── error_handler.py        # domain error → status, HTTPException → JSON, unknown → 500 + log
    │   └── auth.py                 # Bearer token, require_auth, require_admin (whole-route)
    └── services/
        ├── password_service.py     # werkzeug scrypt hashing
        ├── token_service.py        # itsdangerous signed, expiring tokens
        └── notification_service.py # order notifications via logging
```

Removed: `controllers.py`, `models.py`, `database.py` (fully replaced).

## Findings addressed

| # | Finding | What was done |
|---|---|---|
| #1 | SQL injection (AP-02) | All queries parameterized; dynamic search built from fixed fragments; `/admin/query` limited to one SELECT on a read-only connection |
| #2 | Unprotected admin endpoints (AP-05) | Whole-route `require_admin`: 401 without/forged token, 403 for non-admins |
| #3 | Plaintext passwords (AP-06) | werkzeug scrypt hashing; verify in code; legacy plaintext rows migrated at boot |
| #4 | Sensitive data exposure (AP-04) | Allow-list serialization (no `senha`); `/health` returns status, counts and version only |
| #5 | Hardcoded secret (AP-01) | `SECRET_KEY` from env, random per boot if missing; admin seed password from `SEED_ADMIN_PASSWORD` or random |
| #6 | God files (AP-03) | Split into config / database / models / controllers / views / middlewares / services |
| #7 | Fat controllers (AP-07) | Controllers ~5–15 lines; rules in models; notifications in a service |
| #8 | No auth token (AP-12) | `/login` returns signed, expiring token |
| #9 | Insecure runtime config (AP-11) | `DEBUG=false`, `HOST=127.0.0.1` defaults; CORS restricted to `http://localhost:3000,http://127.0.0.1:3000`; no hardcoded environment label |
| #10 | Non-atomic writes (AP-10) | Order creation in one `BEGIN IMMEDIATE` transaction with rollback; product delete is a soft delete (`ativo = 0`) so order history stays intact |
| #11 | Global mutable state (AP-09) | Per-request connection in `flask.g`, closed on teardown |
| #12 | Tight coupling (AP-08) | `create_app()` wires settings, DB and token service; models receive the connection as a parameter |
| #13 | N+1 queries (AP-13) | Single JOIN for orders; one `IN (...)` for products; `GROUP BY status` for the report |
| #14 | Duplicated logic (AP-14) | One `_to_dict` and one validator per resource; one `listar()` for both order listings |
| #15 | Missing validation (AP-16) | Type/range checks on all write paths; invalid input → 400; missing order → 404 |
| #16 | Scattered error handling (AP-17) | Central error handlers; no try/except in controllers |
| #17 | print as logging (AP-19) | `logging` everywhere; no emails in logs |
| #18 | Magic numbers (AP-20) | `CATEGORIAS_VALIDAS`, `NOME_MIN/MAX`, `STATUS_VALIDOS`, `FAIXAS_DESCONTO`, `APP_VERSION`, `PORT` setting |
| #19 | Poor naming (AP-21) | `cursor2/3` gone; descriptive names internally (URL contract kept) |
| #20 | Dead code (AP-22) | Unused imports, `SELECT 1`, unused return values removed |
| #21 | Verbose conditionals (AP-23) | Guard clauses; simplified checks |

### Left open on purpose
- **Product and order write routes are still public.** Create, update and delete product, and update order status, need no login. Guarding them would break the original contract. Recommended next step.
- **Demo customer passwords stay in `src/database/seed.py`.** Two low-privilege demo accounts keep known passwords so the documented demo logins still work. They are stored hashed. The admin password does not live in the code.
- **Admin-only error text.** `/admin/query` returns the SQLite error message for an invalid SELECT. Only authenticated admins can see it.

## Intentional contract changes

**Security**
- `GET /usuarios` and `GET /usuarios/<id>` no longer return `senha`.
- `GET /health` no longer returns `secret_key`, `db_path`, `debug` or `ambiente`.
- `POST /admin/reset-db` and `POST /admin/query` require `Authorization: Bearer <admin token>`. No token or a bad token gets 401; a non-admin gets 403.
- `POST /admin/query` accepts only a single SELECT on a read-only connection. Anything else gets 400.
- The default bind host is `127.0.0.1` (was `0.0.0.0`), debug is off by default, and CORS is restricted (was `*`).

**Correctness**
- `PUT /pedidos/<id>/status` on a missing order returns 404 (was 200).
- Invalid types return 400 (were 500): string `preco`, bad `preco_min`/`preco_max`, missing or invalid JSON body, bad item quantities.
- `PUT /produtos/<id>` now runs the same name-length and category checks as create.
- `POST /usuarios` with an existing email returns 409, and an invalid email format returns 400.
- `POST /pedidos` for a user that doesn't exist returns 400.
- `DELETE /produtos/<id>` is a soft delete: the product disappears from every read endpoint, and old orders keep its name.

**Additive**
- `POST /login` adds a `token` key.
- Error responses add `"sucesso": false`.
- Unknown routes return a JSON 404.

## Validation

### Baseline vs. refactored: 25 calls

All 25 status codes match. The only shape differences are the intentional ones above:
- `/health`: four fields removed.
- `/usuarios` and `/usuarios/1`: `senha` removed.
- `/login`: `token` added.
- Error bodies: `sucesso` added.

| Request | Before | After |
|---|---|---|
| GET / | 200 | 200 |
| GET /health | 200 | 200 |
| GET /produtos | 200 | 200 |
| GET /produtos/busca?q=Mouse&preco_min=10 | 200 | 200 |
| GET /produtos/1 | 200 | 200 |
| GET /produtos/9999 | 404 | 404 |
| POST /produtos (valid) | 201 | 201 |
| PUT /produtos/11 | 200 | 200 |
| POST /produtos (missing fields) | 400 | 400 |
| GET /usuarios | 200 | 200 |
| GET /usuarios/1 | 200 | 200 |
| GET /usuarios/999 | 404 | 404 |
| POST /usuarios | 201 | 201 |
| POST /login (valid) | 200 | 200 |
| POST /login (wrong password) | 401 | 401 |
| POST /pedidos (valid) | 201 | 201 |
| POST /pedidos (no stock) | 400 | 400 |
| GET /pedidos | 200 | 200 |
| GET /pedidos/usuario/2 | 200 | 200 |
| PUT /pedidos/1/status (valid) | 200 | 200 |
| PUT /pedidos/1/status (invalid) | 400 | 400 |
| GET /relatorios/vendas | 200 | 200 |
| DELETE /produtos/11 | 200 | 200 |
| POST /admin/query (admin token) | 200 | 200 |
| POST /admin/reset-db (admin token) | 200 | 200 |

### Attack checks: 32 of 32 passed
- **SQL injection:** a login bypass with `' OR '1'='1` gets 401. An injection in the search returns 0 rows. An injection in a signup name is stored as plain text and the table stays intact.
- **Data leaks:** no `senha` in the user list, the user detail or the login response. `/health` leaks no secret, `db_path`, `debug` or `ambiente`.
- **Admin routes:** for both reset-db and query, no token gets 401, a forged token gets 401, and a customer token gets 403. As admin, `DELETE` and stacked statements get 400, and a plain SELECT works with the products intact.
- **Account takeover:** an anonymous `PUT /usuarios/1` with a new email and password is refused (that route doesn't exist). The takeover credentials can't log in. Signing up with `tipo: admin` still creates a `cliente`, and that new user gets 403 on the admin routes. A duplicate email gets 409.
- **Correctness:**
  - A bad login body gets 400.
  - A string `preco` gets 400.
  - A bad `preco_min` gets 400.
  - A status update on a missing order gets 404.
  - A negative quantity gets 400.
  - A missing `quantidade` gets 400, and no orphan order is created.
  - An unknown route gets a JSON 404.
- **CORS** (no `CORS_ORIGINS` set): `Origin: http://evil.example` gets no `Access-Control-Allow-Origin` header. `http://localhost:3000` gets its own origin echoed back, not `*`.

### Re-scan of catalog signals
- **No more:** SQL concatenation, `print`, `global`, `cursor2`/`cursor3`, `debug=True`, `0.0.0.0`, `CORS(app)` with no options, or hardcoded secrets.
- **Remaining f-string SQL is safe:** it is built only from fixed fragments. That covers the `?` placeholders for `IN (...)` and the constant table names in `resetar`.
- **Remaining `str(...)` calls are not SQL:** they only build error messages.

```
  ✓ Application boots without errors (python app.py)
  ✓ 25/25 endpoint calls respond as in the baseline (19/19 routes; only the listed intentional changes)
  ✓ 32/32 security attack checks blocked
  ✓ Zero catalog anti-patterns remaining (3 items intentionally left open, listed above)
================================
```
