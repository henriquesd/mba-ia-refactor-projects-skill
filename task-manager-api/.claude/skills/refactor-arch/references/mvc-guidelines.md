# MVC Architecture Guidelines (Phase 3 target)

For a backend/API, "MVC" means:

- **Model** — the domain: data access **and** the business rules about that data.
- **View** — the HTTP surface: route declarations and the JSON representation sent back.
  (In server-rendered apps, templates are also views.)
- **Controller** — the application flow for one request: read input, validate, call
  models/services, pick status code, hand the result to the view.

Dependencies point inward only: `views → controllers → models`. Models never import the web
framework. Controllers never write SQL. Views never contain business rules.

## Target layout

Use the language's conventions for file names (`snake_case.py`, `camelCase.js`,
`PascalCase.cs`). Folder names stay the same in every stack.

```
<root>/
├── <original entry file>        # thin launcher, keeps the original run command working
└── src/                         # (or the existing package root — see "Adapting")
    ├── app.<ext>                # composition root: create app, wire deps, register routes + middlewares
    ├── config/
    │   └── settings.<ext>       # ONLY place that reads env vars; typed settings + safe dev defaults
    ├── database/
    │   └── connection.<ext>     # connection factory, schema creation, seed bootstrap, transactions
    ├── models/                  # one file per aggregate/entity: queries + domain rules + constants
    ├── controllers/             # one file per resource: request flow, validation, status codes
    ├── views/                   # routes (URL → controller) + serializers/presenters
    ├── middlewares/
    │   └── error_handler.<ext>  # central error → HTTP mapping, 404/405/500, logging
    └── services/                # optional: integrations & cross-cutting (email, payment, hashing, notifications)
```

## Layer rules

### config/
- Reads environment variables once; everything else imports settings from here.
- Secrets (`SECRET_KEY`, gateway keys, DB passwords, SMTP passwords) have **no**
  real-looking literal defaults. If missing in development, generate a random value at boot
  (and log a warning) or leave empty and disable the feature that needs it.
- Non-secret values (port, DB path, debug flag) may have safe defaults: `debug=False`.

### models/
- Own all SQL/ORM access for their entity. Parameterized queries only.
- Hold business rules and domain constants (valid statuses, discount tiers, overdue rule,
  password hashing call, stock checks).
- Multi-step writes run inside one transaction (use the helper from `database/`).
- Return plain data (dicts/objects); never framework response objects.
- Raise domain errors (`NotFoundError`, `ValidationError`, `ConflictError`,
  `BusinessRuleError`) instead of returning `{"erro": ...}` dicts.

### controllers/
- One function/method per endpoint. Typical body ≤ ~20 lines:
  parse input → validate → call model/service → return `(data, status)` for the view.
- Validation of request shape lives here (or in a validator module the controller calls).
- No SQL, no ORM session, no `print`. Trigger side effects through services.
- Receive dependencies (models, services) via parameters/constructor or a module the
  composition root configures — not by instantiating DB connections.

### views/
- Declare routes and map each to a controller function. No logic beyond that.
- Serialization lives here or in model `to_dict`-style methods that use an **allow-list**
  (never dump all columns — passwords and hashes must never leave the model).
- Keep URL paths, HTTP methods and response keys identical to the original contract.

### middlewares/
- `error_handler`: maps domain errors to status codes (`ValidationError→400`,
  `UnauthorizedError→401`, `ForbiddenError→403`, `NotFoundError→404`, `ConflictError→409`,
  unknown → 500 with a generic message, full trace to the logger only).
- Also the place for auth guards (e.g. admin token check), request logging, CORS config.

### services/
- Integrations (SMTP, payment gateway), crypto helpers, caches, notification fan-out.
- Configured from `config/`; injected into controllers/models by the composition root.

### Composition root (`src/app.<ext>`)
- Builds the app (factory function: `create_app()` / `createApp()`), loads settings,
  initializes the DB, creates services, registers views and middlewares.
- No business logic. The original entry file only imports it and starts the server.

## Adapting to the project's current state

| Current state | What Phase 3 does |
|---|---|
| Monolith in 1–4 files | Create the full layout under `src/`, move code by responsibility, delete the old files, keep the original entry file as launcher. |
| Nominal layers (`models.py` / `controllers.py` exist but are God files) | Same as monolith; split them per domain into the folders. |
| Partially layered (`models/`, `routes/`, `services/`, `utils/` exist) | Keep the existing package root and folder names that already match a layer (`routes/` *is* the view layer — keep it). Add what is missing (`controllers/`, `config/`, `middlewares/`), move logic out of fat routes into controllers/models, fix models (allow-list serialization, domain rules), dedupe utils. Use an app factory. |
| Already layered | Only fix findings; do not reshuffle folders. |

Never break: the run command, the port, URL paths, HTTP methods, request field names,
success status codes, response keys (minus sensitive fields).

## Definition of done (Phase 3 checklist)

- [ ] Directory structure follows the layout above (adapted)
- [ ] Config extracted to `config/` — no hardcoded secrets left
- [ ] Models abstract all data access
- [ ] Views/routes only route (and serialize)
- [ ] Controllers own the request flow
- [ ] Error handling centralized in middleware
- [ ] Clear entry point / composition root
- [ ] App boots without errors using the original command
- [ ] All original endpoints answer like the baseline (except listed security/correctness changes)


