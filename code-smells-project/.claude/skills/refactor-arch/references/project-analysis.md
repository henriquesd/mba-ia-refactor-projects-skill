# Project Analysis Heuristics (Phase 1)

Goal: build an accurate picture of the project **from evidence**, not assumptions. Every
item you print in the Phase 1 summary must be traceable to a file you read.

## 1. Language detection

Count source files by extension, ignoring `node_modules/`, `venv/`, `.venv/`, `dist/`,
`build/`, `.git/`, `.claude/`, `__pycache__/`.

| Evidence | Language |
|---|---|
| `*.py`, `requirements.txt`, `pyproject.toml`, `Pipfile`, `setup.py` | Python |
| `*.js`/`*.mjs`/`*.cjs` + `package.json` | JavaScript (Node.js) |
| `*.ts` + `tsconfig.json` | TypeScript |
| `*.java`, `pom.xml`, `build.gradle` | Java |
| `*.cs`, `*.csproj`, `*.sln` | C# / .NET |
| `*.go`, `go.mod` | Go |
| `*.rb`, `Gemfile` | Ruby |
| `*.php`, `composer.json` | PHP |

The language with most source lines wins; mention secondary languages if relevant.
Version hints: `python_requires`, `.python-version`, `engines.node` in `package.json`,
`<java.version>`, `go 1.x` line, `TargetFramework`.

## 2. Framework detection

Read the dependency manifest first, then confirm with imports / bootstrap code.

| Manifest entry | Code signal | Framework |
|---|---|---|
| `flask` | `Flask(__name__)`, `@app.route`, `Blueprint` | Flask |
| `django` | `settings.py`, `urls.py`, `INSTALLED_APPS` | Django |
| `fastapi` | `FastAPI()`, `@app.get` | FastAPI |
| `express` | `require('express')`, `app.get(` | Express |
| `@nestjs/core` | `@Controller()`, `@Module()` | NestJS |
| `fastify` / `koa` / `hapi` | `fastify()`, `new Koa()` | Fastify / Koa / Hapi |
| `spring-boot-starter-web` | `@RestController` | Spring Boot |
| `Microsoft.AspNetCore` | `WebApplication.CreateBuilder`, `[ApiController]` | ASP.NET Core |
| `github.com/gin-gonic/gin` | `gin.Default()` | Gin |
| `rails` | `config/routes.rb` | Rails |
| `laravel/framework` | `routes/web.php`, `artisan` | Laravel |

Report the **exact pinned version** (`flask==3.1.1`, `"express": "^4.18.2"`). If only a range
is pinned, report the range and, when a lock file exists, the resolved version.

List runtime dependencies only (skip dev/test tooling).

## 3. Database detection

| Evidence | Engine / access style |
|---|---|
| `import sqlite3`, `sqlite3.connect`, `require('sqlite3')`, `:memory:` | SQLite, raw driver |
| `flask_sqlalchemy`, `SQLAlchemy()`, `db.Model` | SQLAlchemy ORM (engine from `SQLALCHEMY_DATABASE_URI`) |
| `psycopg2`, `pg`, `postgres://` | PostgreSQL |
| `pymysql`, `mysql2`, `mysql://` | MySQL |
| `mongoose`, `pymongo`, `mongodb://` | MongoDB |
| `sequelize`, `typeorm`, `prisma`, `knex` | Node ORMs / query builders |
| `@Entity`, `JpaRepository` | JPA / Hibernate |
| `DbContext` | Entity Framework |

**Tables**: collect from `CREATE TABLE` statements, ORM model classes (`__tablename__`,
`@Entity`, `sequelize.define`), migrations, or seed scripts. Note where schema creation
happens (at import time? in a request? in a migration?) — it matters for Phase 3.

## 4. Domain detection

Infer from table/entity names, route paths and seed data. Write one plain sentence and the
main entities. Examples:

- tables `produtos, pedidos, usuarios` + routes `/produtos`, `/pedidos` → *E-commerce API*
- tables `courses, enrollments, payments` + route `/checkout` → *LMS (course sales) API with checkout*
- tables `tasks, categories, users` + routes `/tasks`, `/reports` → *Task Manager API*

## 5. Architecture mapping

For each source file write down which responsibilities it holds:

- **R** routing / HTTP binding · **C** request parsing, validation, flow control
- **B** business rules · **D** data access / SQL · **S** schema / seeding
- **P** presentation / serialization · **X** config / secrets · **I** integrations (email, payment)

Then classify:

| Pattern | Signals | Label |
|---|---|---|
| Monolith / God file | one or few files each holding 4+ of R/C/B/D/X | `Monolithic — no layer separation` |
| Flat "pseudo-layers" | files named `models`/`controllers` but `models` holds B+D+P for every domain, controllers reach into the DB | `Monolithic with nominal layers` |
| Partially layered | folders `models/`, `routes/`, `services/` exist, but routes hold B+D+P, no controllers, no config module | `Partially layered — fat routes, missing controller/config layers` |
| Layered MVC | thin routes → controllers → models; config + error middleware isolated | `Layered (MVC)` |

## 6. Entry point & run command

- Python: file with `if __name__ == "__main__":` / `app.run(...)`; check the README.
- Node: `main` / `scripts.start` in `package.json`; look for `app.listen(`.
- Others: `Main`, `Program.cs`, `main.go`, `bin/rails`.

Record host/port (`port=5000`, `config.port`, `PORT` env).

## 7. Endpoint inventory

Grep route declarations and list `METHOD /path → handler (file:line)`:

- Flask: `@app.route(`, `@<bp>.route(`, `app.add_url_rule(` (methods default to GET)
- Express: `app.<verb>(`, `router.<verb>(`, `app.use('/prefix', router)` (prefix!)
- FastAPI: `@app.get(` … · Spring: `@GetMapping` … · ASP.NET: `[HttpGet]`, `app.MapGet(`

Also note any admin / debug / destructive endpoints — they are usually audit findings.

## 8. Counting

- `Source files`: application source files only (exclude manifests, lock files, `.http`,
  README, the skill itself).
- `Lines of code`: total lines of those files (`wc -l`), rounded with `~`.


