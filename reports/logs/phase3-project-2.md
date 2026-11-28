# Phase 3 output — Project 2: ecommerce-api-legacy

Output of the `refactor-arch` skill after answering `y` to the Phase 2 confirmation. The skill booted the app and called every endpoint before and after the refactor.

```
================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
src/
├── app.js                       launcher (npm start)
├── server.js                    composition root: createApp(settings)
├── errors.js                    AppError, ValidationError, UnauthorizedError, NotFoundError, PaymentDeclinedError
├── config/settings.js
├── database/connection.js       promisified sqlite, transaction(), schema, seed
├── models/       userModel, courseModel, enrollmentModel, paymentModel, auditLogModel, financialReportModel
├── services/     logger, passwordHasher, paymentGateway, checkoutService
├── controllers/  checkoutController, reportController, userController
├── views/routes.js
└── middlewares/  asyncHandler, requireAdmin, errorHandler
.env.example (new) · api.http (now sends X-Admin-Token)
Deleted: src/AppManager.js, src/utils.js

## Findings addressed
#1  Hardcoded secrets → env vars via config/settings.js, no secret defaults
#2  Card/key in logs → only ****last4 is logged, key never logged
#3  Unprotected admin → requireAdmin (X-Admin-Token, timing-safe compare)
#4  Insecure passwords → scrypt + random salt, seed is hashed, no "123456" default
#5  God class → split into layers
#6  Fat route → controller (input) + checkoutService (rules)
#7  Non-atomic writes → one transaction for checkout, delete also removes enrollments and payments
#8  No DI → composition root injects db and services
#9  Global state → globalCache/totalRevenue removed
#10 N+1 → one LEFT JOIN query
#11 Callback hell → async/await
#12 Swallowed errors → central errorHandler, real 404
#13 Validation → card, email, c_id, id checked. Numeric card no longer crashes the server
#14 Duplicated counters → gone with the JOIN
#15 console.log → logger service
#16 Magic values → APPROVED_CARD_PREFIX, PAYMENT_STATUS, port in config
#17 Naming → usr/eml/pwd/c_id/card mapped to clear names in the controller
#18 Dead code → removed

## Intentional contract changes
- GET /api/admin/financial-report and DELETE /api/users/:id now need the X-Admin-Token header (401 without it). Locked if ADMIN_TOKEN is not set.
- DELETE of a missing user → 404 "Usuário não encontrado" (was 200)
- DELETE success text → "Usuário deletado". It also removes the user's enrollments and payments, so they leave the report.
- New user without pwd → 400 (was a silent "123456")
- Bad card/email/c_id/id or malformed JSON → 400 (was a crash or 500)
- A declined payment no longer creates the user

## Validation
  ✓ Application boots without errors (npm start)
  ✓ 3/3 endpoints respond as in the baseline (11 calls, all differences listed above)
  ✓ Zero catalog anti-patterns remaining (only console use left is inside the logger)
================================
```

_generated with AI_
