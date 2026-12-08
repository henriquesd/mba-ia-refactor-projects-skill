# Anti-Pattern Catalog (Phase 2)

Each entry has a fixed **severity**, concrete **detection signals** (things you can grep or
see), and the **playbook recipe** (`refactoring-playbook.md`) that fixes it. Signals are
given for several stacks; translate them to the stack detected in Phase 1.

Severity scale (MVC / SOLID based):

- **CRITICAL** — security hole, exposed sensitive data, or total lack of separation of
  responsibilities (God class with DB + logic + routing).
- **HIGH** — strong MVC/SOLID violation that makes maintenance and testing hard (business
  logic in controllers/routes, tight coupling without DI, global mutable state, unsafe
  runtime config, data-integrity risks).
- **MEDIUM** — standardization, duplication or moderate performance problems (N+1, missing
  validation, scattered error handling, deprecated APIs).
- **LOW** — readability: naming, magic numbers, dead code, verbose conditionals.

| ID | Name | Severity | Playbook |
|---|---|---|---|
| AP-01 | Hardcoded credentials / secrets | CRITICAL | PB-01 |
| AP-02 | SQL injection via string building | CRITICAL | PB-02 |
| AP-03 | God class / God file | CRITICAL | PB-03 |
| AP-04 | Sensitive data exposure (responses / logs) | CRITICAL | PB-04 |
| AP-05 | Unprotected destructive / admin endpoint | CRITICAL | PB-05 |
| AP-06 | Insecure password storage | CRITICAL | PB-06 |
| AP-07 | Fat controller / fat route (business logic in the HTTP layer) | HIGH | PB-07 |
| AP-08 | Tight coupling, no dependency injection | HIGH | PB-08 |
| AP-09 | Global mutable state | HIGH | PB-08 |
| AP-10 | Non-atomic multi-step writes / orphaned data | HIGH | PB-09 |
| AP-11 | Insecure runtime configuration (debug in prod, open binding) | HIGH | PB-01 |
| AP-12 | Fake or missing authentication token | HIGH | PB-06 |
| AP-13 | N+1 queries | MEDIUM | PB-10 |
| AP-14 | Duplicated logic | MEDIUM | PB-11 |
| AP-15 | Deprecated / obsolete APIs | MEDIUM | PB-12 |
| AP-16 | Missing or inconsistent input validation | MEDIUM | PB-13 |
| AP-17 | Scattered error handling / swallowed exceptions | MEDIUM | PB-14 |
| AP-18 | Callback hell (nested async callbacks) | MEDIUM | PB-15 |
| AP-19 | `print`/`console.log` used as logging | MEDIUM | PB-14 |
| AP-20 | Magic numbers / magic strings | LOW | PB-16 |
| AP-21 | Poor naming (cryptic identifiers) | LOW | PB-16 |
| AP-22 | Dead code / unused imports | LOW | PB-17 |
| AP-23 | Verbose boolean conditionals / deep nesting | LOW | PB-17 |

---

## CRITICAL

### AP-01 — Hardcoded credentials / secrets
**Signals**
- String literals assigned to names like `SECRET_KEY`, `password`, `pass`, `pwd`,
  `api_key`, `token`, `*_KEY`, `dbPass`, `smtp*`, `email_password`, `paymentGatewayKey`.
- Literals with key prefixes: `pk_live_`, `sk_live_`, `AKIA`, `ghp_`, `xoxb-`.
- DB URIs with user:password inside (`postgres://user:pass@`).
- Secrets echoed back in an endpoint (e.g. a health check returning `secret_key`).
**Why CRITICAL**: anyone with repo access owns production; rotating requires a deploy.
**Fix**: config module reading environment variables (PB-01).

### AP-02 — SQL injection via string building
**Signals**
- SQL text concatenated with variables: `"... WHERE id = " + str(id)`, `'" + nome + "'`,
  f-strings / template literals with `${}` / `%s` formatting **inside** the SQL string
  passed to `execute`, `query`, `run`, `raw`.
- `LIKE '%" + term + "%'`.
- Endpoint that executes SQL received from the request body.
**Why CRITICAL**: login bypass (`' OR '1'='1`), data theft, data loss.
**Fix**: parameterized queries / ORM (PB-02).

### AP-03 — God class / God file
**Signals**
- One file or class that holds 4+ of: routing, request parsing, business rules, SQL,
  schema creation, seeding, serialization, config — usually for several domains.
- Class names like `AppManager`, `Manager`, `Utils`, `Helper` with DB handle + routes.
- File > ~300 lines mixing unrelated entities (products + users + orders + reports).
**Why CRITICAL**: impossible to test in isolation; every change touches everything.
**Fix**: split by layer and by domain (PB-03).

### AP-04 — Sensitive data exposure
**Signals**
- Serializers / `to_dict` / `SELECT *` mapped straight to the response including
  `password`, `senha`, `pass`, `hash`, tokens, secrets.
- Logging full card numbers, passwords, keys: `console.log(\`... ${card}\`)`.
- Health/debug endpoints returning config (`secret_key`, `db_path`, `debug`).
- Raw exception text returned to clients (`jsonify({"erro": str(e)})`) — leaks internals
  (count it here only when it reveals SQL/paths; otherwise AP-17).
**Fix**: explicit response DTO / allow-list serialization, masked logging (PB-04).

### AP-05 — Unprotected destructive / admin endpoint
**Signals**
- Routes like `/admin/*`, `/reset`, `/query`, `/debug`, `DELETE` on whole tables, with no
  authentication/authorization check.
- Endpoint that executes arbitrary SQL or shell commands from the request.
- Account routes (`PUT`/`PATCH`/`DELETE /users/<id>`, change email/password/role/active)
  callable without a token, or by a user other than the account owner.
- **Field-level guard only**: the handler checks auth *only when* a sensitive field
  (`role`, `is_admin`) is in the body, e.g. `if 'role' in data: require_admin()`. The rest
  of the route is still open, so an attacker changes the admin's email/password, logs in as
  the admin and then sets any role. Treat this as unprotected, not as fixed.
**Fix**: guard the **whole route** — authenticate first, then authorize (owner or admin),
then add field rules (only admins change `role`/`active`); restrict scope, or remove (PB-05).

### AP-06 — Insecure password storage
**Signals**
- Passwords inserted as received (plaintext column `senha`/`password`/`pass`).
- Password compared in SQL: `WHERE email = ? AND senha = ?`.
- Fast/broken hashes for passwords: `md5`, `sha1`, unsalted `sha256`, base64, custom loops
  (`badCrypto`).
**Fix**: slow salted KDF — `werkzeug.security`, `bcrypt`, `argon2`, Node `crypto.scrypt`
/ `pbkdf2` (PB-06).

---

## HIGH

### AP-07 — Fat controller / fat route
**Signals**
- Route/controller functions longer than ~30 lines doing validation **and** business rules
  **and** persistence **and** response formatting.
- Business decisions (discount tiers, stock checks, overdue rules, payment approval,
  statistics) computed inside the HTTP handler.
- Side effects (email/SMS/push "notifications") triggered inline in the handler.
- In layered projects: `routes/` files importing the ORM session and models directly and
  doing all the work, with no controller/service in between.
**Fix**: thin route → controller (flow) → model (rules + data) (PB-07).

### AP-08 — Tight coupling, no dependency injection
**Signals**
- Handlers/models calling a module-level `get_db()` / `new Database()` / `new Service()`
  directly instead of receiving it.
- Class constructors that instantiate their own DB connection (`this.db = new sqlite3.Database(...)`).
- Integration clients (SMTP, payment) built inside business code with literal settings.
**Fix**: composition root wires dependencies; pass them in (PB-08).

### AP-09 — Global mutable state
**Signals**
- Module-level `let`/`var`/globals mutated at runtime: `globalCache = {}`,
  `totalRevenue = 0`, `global db_connection`, in-memory lists on singletons used as
  storage (`self.notifications = []`).
- Exported mutable objects shared across requests.
**Fix**: encapsulate in an injected component with a clear interface, or remove (PB-08).

### AP-10 — Non-atomic multi-step writes / orphaned data
**Signals**
- Several `INSERT`/`UPDATE` statements for one business operation without a transaction
  (order + items + stock update; enrollment + payment + audit).
- Early `return` in the middle of a write sequence leaving partial data.
- Deleting a parent row without handling children (`DELETE FROM users` leaving
  enrollments/payments), comments like "ficaram sujos no banco".
- Check-then-act on stock without locking/transaction.
**Fix**: transaction boundary in the model, cascade or explicit child cleanup (PB-09).

### AP-11 — Insecure runtime configuration
**Signals**
- `debug=True`, `DEBUG = True`, `app.run(debug=True, host="0.0.0.0")` hardcoded.
- CORS open to `*` with no config option.
- CORS read from env but with `*` as the default (`os.environ.get("CORS_ORIGINS", "*")`,
  `process.env.CORS_ORIGINS || '*'`) or `CORS_ORIGINS=*` in `.env.example` — still open.
- Environment label hardcoded (`"ambiente": "producao"`) while debug is on.
**Fix**: read from config/env with safe defaults — for CORS a restricted origin list (PB-01).

### AP-12 — Fake or missing authentication token
**Signals**
- Login returns a predictable string: `'fake-jwt-token-' + str(user.id)`.
- Login returns the user row (incl. password) and no token at all.
**Fix**: signed, expiring token (framework signer / JWT) with secret from config (PB-06).

---

## MEDIUM

### AP-13 — N+1 queries
**Signals**
- A query executed inside a loop over the results of another query:
  `for row in rows: cursor.execute("... WHERE pedido_id = " ...)`,
  `for t in tasks: User.query.get(t.user_id)`, `courses.forEach(c => db.all(...))`.
- ORM relationship access inside loops (`len(u.tasks)`) without eager loading.
- One `COUNT(*)` query per status/priority value instead of one `GROUP BY`.
**Fix**: JOIN / `IN (...)` / eager load / `GROUP BY` (PB-10).

### AP-14 — Duplicated logic
**Signals**
- The same block (row→dict mapping, validation rules, overdue calculation, status lists)
  copy-pasted in 2+ places.
- A helper exists (`process_task_data`, `is_overdue`, `validate_email`) but call sites
  re-implement it.
**Fix**: one function/method in the right layer, reused (PB-11).

### AP-15 — Deprecated / obsolete APIs
Check the APIs used against the **detected versions**. Report the old call, the location,
and the modern replacement. Always state in the report whether any were found.

| Stack | Deprecated | Modern equivalent |
|---|---|---|
| Python ≥ 3.12 | `datetime.utcnow()`, `datetime.utcfromtimestamp()` | `datetime.now(timezone.utc)`, `datetime.fromtimestamp(ts, timezone.utc)` |
| SQLAlchemy ≥ 2.0 / Flask-SQLAlchemy ≥ 3.0 | `Model.query.get(id)` (LegacyAPIWarning) | `db.session.get(Model, id)` |
| SQLAlchemy ≥ 2.0 | `engine.execute()`, `session.query(...)` (legacy 1.x style) | `session.execute(select(...))` |
| Flask ≥ 2.3 | `@app.before_first_request`, `flask.json.JSONEncoder`, `JSON_AS_ASCII` config | app factory init, `app.json` provider, `app.json.ensure_ascii` |
| Python | `distutils`, `pkg_resources`, `imp`, `asyncio.get_event_loop()` outside loop | `setuptools`/`packaging`, `importlib.metadata`, `importlib`, `asyncio.run()` |
| Python | bare `except:` | `except SpecificError:` (not deprecated, but flagged with AP-17) |
| Node.js | `new Buffer(x)` | `Buffer.from(x)` / `Buffer.alloc(n)` |
| Node.js | `url.parse()`, `querystring` | `new URL()`, `URLSearchParams` |
| Node.js | `fs.exists()`, `crypto.createCipher()` | `fs.existsSync`/`fs.access`, `crypto.createCipheriv()` |
| Node.js | `util.isArray`, `util._extend` | `Array.isArray`, `Object.assign` |
| Express 4 | `req.param()`, `res.send(status)`, `res.json(status, body)`, `app.del()`, `body-parser` package for JSON | `req.params/query/body`, `res.sendStatus()`, `res.status().json()`, `app.delete()`, `express.json()` |
| JavaScript | `String.prototype.substr` | `slice` / `substring` |
| Java | `new Date()` arithmetic, `Thread.stop`, `new Integer(x)` | `java.time`, cooperative interruption, `Integer.valueOf` |

### AP-16 — Missing or inconsistent input validation
**Signals**
- Request body used without checking type/range (`preco < 0` only on create, not update;
  `priority` compared without `int()`; `request.get_json()` result used without null check
  → `AttributeError` → 500).
- Allowed values (status, category, role) validated in one route and not in another.
- No validation at all on update/PUT endpoints.
**Fix**: one validator per resource, used by every write path (PB-13).

### AP-17 — Scattered error handling / swallowed exceptions
**Signals**
- `try/except Exception` (or bare `except:`) wrapped around every handler body, each
  returning its own error JSON.
- `except: pass`, errors returned as `str(e)`, async callbacks ignoring `err`.
- No framework-level error handler (`@app.errorhandler`, Express error middleware).
**Fix**: central error middleware + domain exceptions (PB-14).

### AP-18 — Callback hell
**Signals**
- 3+ levels of nested callbacks (`db.get(..., (err, x) => { db.run(..., function(err) { ...`).
- Manual counters to know when parallel callbacks finished (`pending--; if (pending === 0)`).
**Fix**: promisify + `async/await` (PB-15).

### AP-19 — `print`/`console.log` as logging
**Signals**: `print("ERRO...")`, `console.log` for errors/events in application code; fake
side effects implemented as prints ("ENVIANDO EMAIL").
**Fix**: standard logger (`logging`, `console` wrapped in a logger module), notifications
moved to a service (PB-14).

---

## LOW

### AP-20 — Magic numbers / magic strings
**Signals**: unexplained literals in logic: `10000`, `0.1`, `0.05`, `5000`, `<= 2`,
`len(x) < 4`, status lists `['pending', 'in_progress', ...]` repeated, `"4"` prefix as
"approved card", port numbers inline.
**Fix**: named constants / enums in the model or config (PB-16).

### AP-21 — Poor naming
**Signals**: single-letter or cryptic names for domain data (`u`, `e`, `p`, `cid`, `cc`,
`d`, `p1..p5`, `cursor2`, `cursor3`), API fields like `usr`, `eml`, `pwd` used deep inside
logic, misleading names (`badCrypto`, `AppManager`).
**Fix**: rename internally; keep external contract field names mapped at the controller
boundary (PB-16).

### AP-22 — Dead code / unused imports
**Signals**: imports never referenced (`import os, sys, json`), exported but unused values
(`totalRevenue`), unused helpers/constants, redundant `SELECT 1` before other queries.
**Fix**: delete (PB-17).

### AP-23 — Verbose boolean conditionals / deep nesting
**Signals**: `if cond: return True else: return False`; 3+ nested `if` to compute one
boolean (overdue checks); `if x == True`; `type(x) == list`.
**Fix**: return the expression, guard clauses, `isinstance` (PB-17).


