# Audit report — Project 1: code-smells-project

Output of the `refactor-arch` skill (Phases 1 and 2), run with `claude "/refactor-arch"` on the original code of `code-smells-project/`.

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python 3
Framework:     Flask 3.1.1
Dependencies:  flask==3.1.1, flask-cors==5.0.1
Database:      SQLite via raw sqlite3 driver (loja.db)
Domain:        E-commerce store API (produtos, usuarios, pedidos, itens_pedido, sales report)
Architecture:  Monolithic with nominal layers — files named controllers/models, but models.py holds SQL + business rules + serialization for all domains, controllers/app.py also run SQL
Entry point:   app.py (python app.py, port 5000)
Source files:  4 files analyzed | ~780 lines of code
DB tables:     produtos, usuarios, pedidos, itens_pedido
Endpoints:     19 routes
================================

================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1 (SQLite / sqlite3 raw driver)
Files:   4 analyzed | ~780 lines of code
Date:    2026-11-28

## Summary
CRITICAL: 6 | HIGH: 6 | MEDIUM: 5 | LOW: 4

## Findings

### #1 [CRITICAL] SQL Injection (AP-02)
File: models.py:28, models.py:47-50, models.py:57-61, models.py:68, models.py:92, models.py:109-111, models.py:126-129, models.py:140, models.py:148-151, models.py:155-166, models.py:174, models.py:188, models.py:192, models.py:220, models.py:224, models.py:279-281, models.py:289-297
Description: Every query is built by string concatenation, e.g.
  "SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'"
  and LIKE '%" + termo + "%' in the search.
Impact: POST /login with email "' OR '1'='1' --" logs in as Admin; /produtos/busca?q= can dump or destroy tables.
Recommendation: Parameterized queries (`?` placeholders) in every model method (PB-02).

### #2 [CRITICAL] Unprotected admin endpoints, incl. arbitrary SQL (AP-05)
File: app.py:47-57, app.py:59-78
Description: POST /admin/reset-db deletes every table; POST /admin/query runs `cursor.execute(query)` with SQL from the request body. No auth at all.
Impact: Anyone on the network can wipe or read the whole database.
Recommendation: Guard with an admin token from config; restrict /admin/query to read-only SELECT or remove it (PB-05).

### #3 [CRITICAL] Hardcoded secrets (AP-01)
File: app.py:7, controllers.py:289, database.py:76-78
Description: SECRET_KEY = "minha-chave-super-secreta-123" hardcoded and echoed by /health; seed admin password "admin123" in source.
Impact: Secret is public to anyone with repo access or who calls /health.
Recommendation: config module reading env vars; random dev secret at boot (PB-01).

### #4 [CRITICAL] Sensitive data exposure (AP-04)
File: models.py:83, models.py:99, controllers.py:285-289, app.py:77-78
Description: GET /usuarios and /usuarios/<id> return the `senha` field; /health returns secret_key, db_path, debug; /admin/query returns raw SQL errors via str(e).
Impact: Any caller gets every user's password and the app secret.
Recommendation: Allow-list serializers without senha; strip config from /health (PB-04).

### #5 [CRITICAL] Plaintext password storage (AP-06)
File: models.py:126-129, models.py:109-111, database.py:76-78
Description: Passwords inserted as received and compared inside SQL (`AND senha = '...'`).
Impact: A DB leak exposes every password in clear text.
Recommendation: werkzeug.security generate_password_hash / check_password_hash (ships with Flask) (PB-06).

### #6 [CRITICAL] God file / no real layer separation (AP-03)
File: models.py:1-314, app.py:1-88
Description: models.py mixes SQL, serialization and business rules (stock checks, discount tiers) for products, users, orders and reports; app.py mixes config, routing and raw SQL admin handlers.
Impact: Nothing can be tested or changed in isolation.
Recommendation: Split by layer and domain: config/, models/, controllers/, routes/, middlewares/ (PB-03).

### #7 [HIGH] Fat controllers with inline side effects (AP-07)
File: controllers.py:24-62, controllers.py:188-220, controllers.py:237-255, controllers.py:264-292
Description: Handlers do validation + business rules; order creation fires "EMAIL/SMS/PUSH" inline; health_check runs SQL in the controller.
Impact: Business rules locked inside HTTP code; hard to reuse/test.
Recommendation: Thin route → controller → model; notifications in a service (PB-07).

### #8 [HIGH] Non-atomic order creation / orphaned data (AP-10)
File: models.py:133-169, models.py:65-70
Description: Order + items + stock updates run without explicit transaction/rollback on a shared connection; stock is check-then-act; deleting a product leaves itens_pedido rows pointing to it.
Impact: A failure mid-loop leaves half an order that the next commit persists; stock can go wrong.
Recommendation: Transaction with rollback in the model; handle child rows (PB-09).

### #9 [HIGH] Global mutable DB connection (AP-09)
File: database.py:4-10
Description: `global db_connection` shared across all threads with check_same_thread=False.
Impact: Concurrent requests share one connection/transaction state.
Recommendation: Per-request connection via flask.g, closed on teardown (PB-08).

### #10 [HIGH] Tight coupling to get_db() (AP-08)
File: models.py:5, models.py:25, models.py:44, (every model function), controllers.py:266, app.py:49, app.py:66
Description: Every function grabs the module-level connection directly.
Impact: Cannot swap DB or test with a test DB.
Recommendation: Composition root (app factory) wires the DB; models receive it (PB-08).

### #11 [HIGH] Insecure runtime configuration (AP-11)
File: app.py:8, app.py:9, app.py:88, controllers.py:286-288
Description: DEBUG=True and app.run(host="0.0.0.0", debug=True) hardcoded; CORS open to all; health says "ambiente": "producao" while debug is on.
Impact: Werkzeug debugger on 0.0.0.0 = remote code execution.
Recommendation: Read debug/host/port/CORS from env with safe defaults (PB-01).

### #12 [HIGH] Login returns no token (AP-12)
File: controllers.py:176-180
Description: Login returns the user row only; no session or token.
Impact: No way to authenticate later requests.
Recommendation: Signed, expiring token (itsdangerous, ships with Flask) using SECRET_KEY (PB-06).

### #13 [MEDIUM] N+1 queries (AP-13)
File: models.py:186-199, models.py:219-231, models.py:239-254
Description: For each order, one query for items, then one per item for product name; report runs one COUNT per status.
Impact: Queries grow with data size.
Recommendation: JOIN for items + names; one GROUP BY status (PB-10).

### #14 [MEDIUM] Duplicated logic (AP-14)
File: models.py:12-21, models.py:31-40, models.py:304-313, models.py:79-86, models.py:95-102, models.py:171-201, models.py:203-233, controllers.py:28-50, controllers.py:72-90
Description: Same row→dict mapping 3x for products, 2x for users; order listing copied twice; product validation copied in create/update.
Impact: Fixes must be made in many places; they already drifted (see #15).
Recommendation: One serializer and one validator per resource (PB-11).

### #15 [MEDIUM] Missing / inconsistent input validation (AP-16)
File: controllers.py:81-90, controllers.py:169-170, controllers.py:239-240, controllers.py:195-201, controllers.py:118-121, controllers.py:43-46
Description: Update skips name length and category checks; login/status call dados.get() without null check (→500); order items not checked (negative quantidade raises stock); non-numeric preco → TypeError 500; bad preco_min → 500; status update on missing order returns 200.
Impact: Bad data in the DB and 500s for client errors.
Recommendation: One validator per resource used on all write paths; 400/404 instead of 500 (PB-13).

### #16 [MEDIUM] Scattered error handling (AP-17)
File: controllers.py:10-12, controllers.py:21-22, controllers.py:60-62, controllers.py:95-96, controllers.py:108-109, controllers.py:125-126, controllers.py:133-134, controllers.py:143-144, controllers.py:164-165, controllers.py:185-186, controllers.py:218-220, controllers.py:226-227, controllers.py:234-235, controllers.py:254-255, controllers.py:261-262, controllers.py:291-292
Description: Every handler wraps `try/except Exception` and returns str(e); no app error handler.
Impact: Leaks internals; inconsistent errors.
Recommendation: Central error middleware + domain exceptions (PB-14).

### #17 [MEDIUM] print() used as logging and fake notifications (AP-19)
File: controllers.py:8, controllers.py:11, controllers.py:57, controllers.py:61, controllers.py:106, controllers.py:161, controllers.py:179, controllers.py:182, controllers.py:208-210, controllers.py:219, controllers.py:248, controllers.py:250, app.py:56, app.py:83-86
Description: print("ENVIANDO EMAIL ..."), print("ERRO: ...").
Impact: No log levels; emails logged in clear.
Recommendation: logging module; notifications service (PB-14).

### #18 [LOW] Magic numbers / strings (AP-20)
File: models.py:257-262, models.py:247-253, controllers.py:47-52, controllers.py:242, app.py:88
Description: Discount tiers 10000/5000/1000 and 0.1/0.05/0.02; status and category lists inline; port 5000 inline.
Impact: Rules hidden and repeated.
Recommendation: Named constants in the model/config (PB-16).

### #19 [LOW] Poor naming (AP-21)
File: models.py:187, models.py:191, models.py:219, models.py:223, controllers.py:14, controllers.py:56
Description: cursor2, cursor3, prod; `id` shadows the builtin.
Impact: Harder to read.
Recommendation: Rename internally; keep URL params (PB-16).

### #20 [LOW] Dead code / unused imports (AP-22)
File: database.py:2, models.py:2, controllers.py:268
Description: `import os` and `import sqlite3` unused; redundant `SELECT 1` before the counts.
Impact: Noise.
Recommendation: Delete (PB-17).

### #21 [LOW] Verbose conditional (AP-23)
File: controllers.py:200
Description: `if not itens or len(itens) == 0` — second check is redundant.
Impact: Noise.
Recommendation: `if not itens` (PB-17).

## Deprecated APIs
None detected for Python 3 + Flask 3.1.1 + flask-cors 5.0.1 + sqlite3.

## Architecture Notes
- Current: Monolithic with nominal layers
- Target:  app factory + config/ + models/ (per domain) + controllers/ + routes/ (blueprints) + middlewares/ (errors, admin auth) + services/ (notifications); app.py becomes a thin launcher

================================
Total: 21 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

_generated with AI_
