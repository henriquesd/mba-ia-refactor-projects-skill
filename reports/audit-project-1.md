# Audit Report — code-smells-project

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python 3.12 (.venv/pyvenv.cfg: 3.12.10)
Framework:     Flask 3.1.1
Dependencies:  flask==3.1.1, flask-cors==5.0.1 (werkzeug 3.1.9 transitive)
Database:      SQLite via raw sqlite3 driver (single global connection, loja.db)
Domain:        E-commerce API (produtos, usuarios, pedidos, itens_pedido, sales report)
Architecture:  Monolithic with nominal layers — files are named models/controllers, but app.py runs SQL, controllers.py runs SQL + business rules, models.py holds SQL + serialization + rules for every domain
Entry point:   app.py (python app.py, port 5000)
Source files:  4 files analyzed | ~780 lines of code
DB tables:     produtos, usuarios, pedidos, itens_pedido
Endpoints:     19 routes
================================
```

### Endpoint inventory (original code)

| Method | Path | Handler |
|---|---|---|
| GET | `/produtos` | listar_produtos (controllers.py:5) |
| GET | `/produtos/busca` | buscar_produtos (controllers.py:111) |
| GET | `/produtos/<id>` | buscar_produto (controllers.py:14) |
| POST | `/produtos` | criar_produto (controllers.py:24) |
| PUT | `/produtos/<id>` | atualizar_produto (controllers.py:64) |
| DELETE | `/produtos/<id>` | deletar_produto (controllers.py:98) |
| GET | `/usuarios` | listar_usuarios (controllers.py:128) |
| GET | `/usuarios/<id>` | buscar_usuario (controllers.py:136) |
| POST | `/usuarios` | criar_usuario (controllers.py:146) |
| POST | `/login` | login (controllers.py:167) |
| POST | `/pedidos` | criar_pedido (controllers.py:188) |
| GET | `/pedidos` | listar_todos_pedidos (controllers.py:229) |
| GET | `/pedidos/usuario/<id>` | listar_pedidos_usuario (controllers.py:222) |
| PUT | `/pedidos/<id>/status` | atualizar_status_pedido (controllers.py:237) |
| GET | `/relatorios/vendas` | relatorio_vendas (controllers.py:257) |
| GET | `/health` | health_check (controllers.py:264) |
| GET | `/` | index (app.py:32) |
| POST | `/admin/reset-db` | reset_database (app.py:47) |
| POST | `/admin/query` | executar_query (app.py:59) |

> Line numbers below refer to the **original** code, before the Phase 3 refactor.

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python 3.12 + Flask 3.1.1 (SQLite / sqlite3 raw driver)
Files:   4 analyzed | ~780 lines of code
Date:    2026-12-08
```

## Summary
CRITICAL: 6 | HIGH: 6 | MEDIUM: 5 | LOW: 4

## Findings

### #1 [CRITICAL] SQL Injection (AP-02)
File: models.py:28, models.py:47-50, models.py:57-61, models.py:68, models.py:92, models.py:109-111, models.py:126-129, models.py:140, models.py:148-151, models.py:155, models.py:157-161, models.py:163-166, models.py:174, models.py:188, models.py:192, models.py:220, models.py:224, models.py:279-281, models.py:289-299, app.py:59-78
Description: Every query is built by concatenation, e.g. `"SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'"`. `POST /admin/query` executes any SQL received in the body.
Impact: Login bypass with `' OR '1'='1`, data theft, data loss.
Recommendation: Parameterized queries in every model function; remove or restrict the raw-SQL endpoint (PB-02).

### #2 [CRITICAL] Unprotected destructive admin endpoints (AP-05)
File: app.py:47-57, app.py:59-78
Description: `POST /admin/reset-db` deletes every table and `POST /admin/query` runs arbitrary SQL, both with no authentication.
Impact: One anonymous request wipes or takes over the database.
Recommendation: Guard the whole route with an admin token (401/403); make `/admin/query` admin-only and read-only SELECT (PB-05).

### #3 [CRITICAL] Plaintext password storage (AP-06)
File: database.py:75-83, models.py:126-129, models.py:109-111
Description: `senha` stored exactly as typed; login compares the password inside SQL (`WHERE email = ... AND senha = ...`).
Impact: A database leak exposes every password.
Recommendation: Hash with `werkzeug.security`, verify in code, migrate seeded/legacy rows (PB-06).

### #4 [CRITICAL] Sensitive data exposure (AP-04)
File: models.py:79-86, models.py:95-102, controllers.py:276-290
Description: `GET /usuarios` and `GET /usuarios/<id>` return `senha`; `/health` returns `secret_key`, `db_path`, `debug`.
Impact: Anyone can read all passwords and the application secret.
Recommendation: Allow-list serialization; health returns status and counts only (PB-04).

### #5 [CRITICAL] Hardcoded secret (AP-01)
File: app.py:7, controllers.py:289
Description: `app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"`, also echoed by `/health`.
Impact: Anyone with repo access can forge signed data; rotation needs a deploy.
Recommendation: Config module reading environment variables; random dev value when missing (PB-01).

### #6 [CRITICAL] God files (AP-03)
File: models.py:1-314, app.py:1-88, database.py:1-86
Description: models.py mixes SQL, serialization and business rules (stock checks, discount tiers) for 4 domains; app.py mixes config, routing and raw SQL; database.py mixes connection, schema and seed.
Impact: Nothing can be tested or changed in isolation.
Recommendation: Split by layer and domain: config, models per entity, controllers, routes, app factory (PB-03).

### #7 [HIGH] Fat controllers / fat routes (AP-07)
File: controllers.py:24-62, controllers.py:188-220, controllers.py:237-255, controllers.py:264-290, app.py:47-78
Description: Handlers do validation, category rules, fake "ENVIANDO EMAIL/SMS/PUSH" notifications, and some run SQL directly (health, admin routes).
Impact: Business rules live in the HTTP layer and cannot be reused or tested.
Recommendation: Thin route → controller → model; notifications in a service (PB-07).

### #8 [HIGH] Missing authentication token (AP-12)
File: controllers.py:176-180
Description: Login returns the user row and no token; no route ever checks the caller.
Impact: No route can be protected, including admin ones.
Recommendation: Signed, expiring token (itsdangerous, shipped with Flask) using the config secret (PB-06).

### #9 [HIGH] Insecure runtime configuration (AP-11)
File: app.py:8, app.py:9, app.py:88, controllers.py:286-288
Description: `DEBUG = True`; `CORS(app)` open to `*`; `app.run(host="0.0.0.0", debug=True)`; `/health` reports `"ambiente": "producao"` with debug on.
Impact: The Werkzeug debugger is reachable from the network; any site can call the API.
Recommendation: Settings from env with safe defaults; CORS restricted origin list (PB-01).

### #10 [HIGH] Non-atomic order writes / orphaned data (AP-10)
File: models.py:139-168, models.py:65-70
Description: Stock check, then order + items + stock updates with no transaction. If an item fails halfway (e.g. missing `quantidade`), the half-written order stays on the shared connection and is committed by the next request. Deleting a product leaves its `itens_pedido` rows behind.
Impact: Orphan orders and wrong stock levels.
Recommendation: One transaction with rollback; define product deletion semantics (PB-09).

### #11 [HIGH] Global mutable state (AP-09)
File: database.py:4-11
Description: One global `db_connection` with `check_same_thread=False` shared by every request and thread.
Impact: Requests can commit each other's partial transactions; thread races.
Recommendation: Per-request connection in Flask `g`, closed on teardown (PB-08).

### #12 [HIGH] Tight coupling, no dependency injection (AP-08)
File: models.py (every function calls get_db()), controllers.py:3, controllers.py:266, app.py:4, app.py:49, app.py:66
Description: Every layer imports and calls the global DB accessor directly.
Impact: Hard to test or swap components.
Recommendation: App factory wires the DB and services; models receive the connection (PB-08).

### #13 [MEDIUM] N+1 queries (AP-13)
File: models.py:187-199, models.py:219-231, models.py:239-254, models.py:155
Description: Item and product queries inside the order loop; 5 separate COUNT queries in the report; product price fetched a second time per item.
Impact: Latency grows with data volume.
Recommendation: JOIN, `IN (...)`, `GROUP BY status` (PB-10).

### #14 [MEDIUM] Duplicated logic (AP-14)
File: models.py:12-21, models.py:31-40, models.py:304-313, models.py:79-86, models.py:95-102, models.py:171-201, models.py:203-233, controllers.py:28-50, controllers.py:72-90
Description: Product mapping ×3, user mapping ×2, order listing ×2, product validation ×2 — all copy-pasted.
Impact: Fixes applied to one copy are missed in others (e.g. update lacks the category check).
Recommendation: One serializer and one validator per resource (PB-11).

### #15 [MEDIUM] Missing / inconsistent validation (AP-16)
File: controllers.py:81-90, controllers.py:43-46, controllers.py:118-121, controllers.py:169-170, controllers.py:195-201, controllers.py:239-240, controllers.py:245, models.py:144
Description: Update skips name/category checks; string `preco` → TypeError 500; bad `preco_min` → ValueError 500; missing JSON body on login/status → 500; item quantities never checked (negative/missing); status update on a missing order returns 200.
Impact: Bad data accepted; clients see 500s.
Recommendation: One validator per resource; 404 for missing orders (PB-13).

### #16 [MEDIUM] Scattered error handling (AP-17)
File: controllers.py:10-12, controllers.py:21-22, controllers.py:60-62, controllers.py:95-96, controllers.py:108-109, controllers.py:125-126, controllers.py:133-134, controllers.py:143-144, controllers.py:164-165, controllers.py:185-186, controllers.py:218-220, controllers.py:226-227, controllers.py:234-235, controllers.py:254-255, controllers.py:261-262, controllers.py:291-292, app.py:77-78
Description: Every handler wraps its body in `try/except Exception` returning `str(e)`; no `@app.errorhandler`.
Impact: Internals leak to clients; inconsistent error format.
Recommendation: Central error handlers + domain exceptions (PB-14).

### #17 [MEDIUM] print used as logging (AP-19)
File: controllers.py:8, controllers.py:11, controllers.py:57, controllers.py:61, controllers.py:106, controllers.py:161, controllers.py:179, controllers.py:182, controllers.py:208-210, controllers.py:219, controllers.py:248, controllers.py:250, app.py:56, app.py:83-86
Description: Errors and fake notifications are `print` calls; emails printed on login.
Impact: No levels or routing; PII in stdout.
Recommendation: `logging` module; notifications in a service (PB-14).

### #18 [LOW] Magic numbers / strings (AP-20)
File: controllers.py:47-52, controllers.py:242, models.py:257-262, app.py:88, app.py:35, controllers.py:285
Description: Name limits 2/200, category list, status list, discount tiers 10000/5000/1000 with 0.1/0.05/0.02, port 5000, version "1.0.0" duplicated.
Impact: Rules hidden in code; easy to drift.
Recommendation: Named constants in the model/config (PB-16).

### #19 [LOW] Poor naming (AP-21)
File: models.py:187, models.py:191, models.py:219, models.py:223, controllers.py:14, controllers.py:56, controllers.py:64, controllers.py:98, controllers.py:160
Description: `cursor2` / `cursor3`; `id` shadows the Python builtin.
Impact: Readability.
Recommendation: Rename internally, keep URL contract (PB-16).

### #20 [LOW] Dead code / unused imports (AP-22)
File: models.py:2, database.py:2, controllers.py:268, models.py:63, models.py:70, models.py:283
Description: Unused `import sqlite3` and `import os`; redundant `SELECT 1`; `return True` values never read.
Impact: Noise.
Recommendation: Delete (PB-17).

### #21 [LOW] Verbose conditionals (AP-23)
File: controllers.py:200, controllers.py:17-20, controllers.py:139-142
Description: `if not itens or len(itens) == 0`; `if/else` after `return`.
Impact: Readability.
Recommendation: Guard clauses (PB-17).

## Deprecated APIs
None detected for Python 3.12 + Flask 3.1.1 + flask-cors 5.0.1 + sqlite3.

## Architecture Notes
- Current: Monolithic with nominal layers
- Target:  `src/` with config/, database/, models/ (per entity), controllers/, views/routes.py, middlewares/ (errors + auth), services/, `create_app()` composition root; `app.py` stays as thin launcher

```
================================
Total: 21 findings
================================
```
