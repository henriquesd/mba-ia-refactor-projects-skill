# Audit report — Project 2: ecommerce-api-legacy

Output of the `refactor-arch` skill (Phases 1 and 2), run with `claude "/refactor-arch"` on the original code of `ecommerce-api-legacy/`.

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      JavaScript (Node.js, runtime v24.17.0)
Framework:     Express ^4.18.2 (lock: 4.22.1)
Dependencies:  express, sqlite3 (^5.1.6, lock: 5.1.7)
Database:      SQLite (in-memory `:memory:`) via raw sqlite3 driver
Domain:        LMS API that sells courses through a checkout flow (users, courses, enrollments, payments, audit_logs)
Architecture:  Monolithic, no layer separation. `AppManager` holds the DB, schema, seed, routes, SQL and business rules
Entry point:   src/app.js (`npm start`, port 3000)
Source files:  3 files analyzed | ~180 lines of code
DB tables:     users, courses, enrollments, payments, audit_logs
Endpoints:     3 routes
================================

================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript + Express 4.22.1 (SQLite in-memory / sqlite3 5.1.7)
Files:   3 analyzed | ~180 lines of code
Date:    2026-11-28

## Summary
CRITICAL: 5 | HIGH: 4 | MEDIUM: 6 | LOW: 3

## Findings

### #1 [CRITICAL] Hardcoded credentials / secrets (AP-01)
File: src/utils.js:2-5
Description: config holds literals: dbPass "senha_super_secreta_prod_123", paymentGatewayKey "pk_live_1234567890abcdef", dbUser, smtpUser.
Impact: Anyone who can read the repo has the live payment key and the prod DB password.
Recommendation: Config module that reads env vars. No real-looking defaults for secrets (PB-01).

### #2 [CRITICAL] Card number and gateway key written to logs (AP-04)
File: src/AppManager.js:45
Description: console.log(`Processando cartão ${cc} na chave ${config.paymentGatewayKey}`)
Impact: Full card numbers (PCI data) and the live key end up in stdout/log storage.
Recommendation: Log only the last 4 digits. Never log the key (PB-04).

### #3 [CRITICAL] Unprotected admin / destructive endpoints (AP-05)
File: src/AppManager.js:80, src/AppManager.js:131-137
Description: GET /api/admin/financial-report (student names + revenue) and DELETE /api/users/:id have no auth check at all.
Impact: Anyone can read financial data or delete any user.
Recommendation: Admin-token middleware, token comes from config (PB-05).

### #4 [CRITICAL] Insecure password storage (AP-06)
File: src/utils.js:17-23, src/AppManager.js:68, src/AppManager.js:18
Description: badCrypto = base64 prefix repeated, cut to 10 chars (reversible, no salt). Missing pwd silently becomes "123456". Seed user stored with plaintext '123'.
Impact: Every password is trivially recoverable. Many users share the default password.
Recommendation: crypto.scrypt with a random salt. Seed with a hashed password (PB-06).

### #5 [CRITICAL] God class (AP-03)
File: src/AppManager.js:4-139
Description: AppManager opens the DB, creates the schema, seeds data, registers routes, runs SQL and holds payment/report rules for 3 domains.
Impact: Nothing can be tested alone. Every change touches everything.
Recommendation: Split into config / db / models / controllers / routes / middlewares (PB-03).

### #6 [HIGH] Fat route: checkout business logic in the handler (AP-07)
File: src/AppManager.js:28-78
Description: A 50-line handler does validation, user lookup/creation, password hashing, payment approval (cc.startsWith("4")), enrollment, payment, audit and caching.
Impact: Payment rules can't be reused or tested. The HTTP layer owns the domain.
Recommendation: Route → CheckoutController → services/models (PB-07).

### #7 [HIGH] Non-atomic writes / orphaned data (AP-10)
File: src/AppManager.js:50-61, src/AppManager.js:133-135
Description: The user + enrollment + payment + audit inserts have no transaction. If the payment insert fails, the enrollment stays. DELETE users leaves enrollments/payments behind (the code even says "ficaram sujos no banco").
Impact: Inconsistent data: paid-for courses with no payment, orphan rows.
Recommendation: BEGIN/COMMIT/ROLLBACK in the model. Clean up child rows on delete (PB-09).

### #8 [HIGH] Tight coupling, no DI (AP-08)
File: src/AppManager.js:7, src/AppManager.js:2
Description: The constructor does `new sqlite3.Database(':memory:')`. Handlers import the global config directly.
Impact: The DB can't be swapped or mocked in tests.
Recommendation: A composition root builds the DB and injects it into models/controllers (PB-08).

### #9 [HIGH] Global mutable state (AP-09)
File: src/utils.js:9-15, src/utils.js:25
Description: Module-level `globalCache = {}` grows on every checkout and is never read or evicted. Mutable `totalRevenue` is exported.
Impact: Memory leak, shared state between requests.
Recommendation: Remove (nothing reads it) (PB-08).

### #10 [MEDIUM] N+1 queries in the financial report (AP-13)
File: src/AppManager.js:83-106
Description: 1 query for courses, then 1 per course for enrollments, then 2 per enrollment (users, payments).
Impact: 1 + C + 2E queries. Gets slow as data grows.
Recommendation: One LEFT JOIN query, grouped in JS (PB-10).

### #11 [MEDIUM] Callback hell (AP-18)
File: src/AppManager.js:37-77, src/AppManager.js:83-128
Description: 6 nested callback levels in checkout. Manual counters (coursesPending--, enrPending--) in the report.
Impact: Hard to read. Easy to send two responses or none.
Recommendation: Promisify sqlite3 and use async/await (PB-15).

### #12 [MEDIUM] Swallowed errors / no central handler (AP-17)
File: src/AppManager.js:57, src/AppManager.js:92-93, src/AppManager.js:104-106, src/AppManager.js:133-135, src/app.js:5-10
Description: Audit insert err ignored. Report ignores err, so `enrollments.length` throws on undefined. DELETE ignores err and always says "deleted", even for an id that doesn't exist. No Express error middleware.
Impact: Silent failures, false success messages, and an uncaught throw inside a callback crashes the process.
Recommendation: Domain errors + error middleware. 404 when the user doesn't exist (PB-14).

### #13 [MEDIUM] Missing input validation (AP-16)
File: src/AppManager.js:35, src/AppManager.js:46, src/AppManager.js:132
Description: Only checks that fields are truthy. `card` is not type-checked: a numeric card makes `cc.startsWith` throw inside a callback, which crashes the server. Email format and :id are not validated.
Impact: One bad request can take the whole API down.
Recommendation: Checkout validator in the controller layer (PB-13).

### #14 [MEDIUM] Duplicated completion logic (AP-14)
File: src/AppManager.js:96-98, src/AppManager.js:119-121
Description: The block "report.push; coursesPending--; if 0 res.json" is copied twice.
Impact: Fixing one copy and forgetting the other gives hanging or double responses.
Recommendation: Goes away with the single JOIN query + async/await (PB-11).

### #15 [MEDIUM] console.log as logging (AP-19)
File: src/AppManager.js:45, src/utils.js:13, src/app.js:13
Description: Ad-hoc console.log for payment events and cache writes.
Impact: No levels, no way to silence or route logs.
Recommendation: Small logger module (PB-14).

### #16 [LOW] Magic numbers / strings (AP-20)
File: src/AppManager.js:46, src/AppManager.js:68, src/AppManager.js:108, src/utils.js:6, src/utils.js:19
Description: "4" prefix means approved, "123456" default password, 'PAID'/'DENIED' literals, port 3000 inline, loop of 10000.
Impact: Hidden rules, easy to get out of sync.
Recommendation: Named constants / config (PB-16).

### #17 [LOW] Poor naming (AP-21)
File: src/AppManager.js:26-33, src/utils.js:17, src/AppManager.js:4
Description: u, e, p, cid, cc, self, badCrypto, AppManager.
Impact: Code is hard to read.
Recommendation: Map usr/eml/pwd/c_id/card to clear names at the controller edge. The API field names stay (PB-16).

### #18 [LOW] Dead code / unused values (AP-22)
File: src/AppManager.js:2, src/utils.js:2-3, src/utils.js:5, src/utils.js:10, src/utils.js:25
Description: totalRevenue is imported but never used. dbUser/dbPass/smtpUser are never used. globalCache is exported but never read.
Impact: Noise, plus secrets with no purpose.
Recommendation: Delete (PB-17).

## Deprecated APIs
None detected for Node.js 24 + Express 4.22.1 + sqlite3 5.1.7 (uses Buffer.from, express.json, app.delete, res.status().send).

## Architecture Notes
- Current: Monolithic, no layer separation
- Target:  src/{config,db,models,services,controllers,routes,middlewares} + composition root (src/server.js); src/app.js stays as a thin launcher

================================
Total: 18 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

_generated with AI_
