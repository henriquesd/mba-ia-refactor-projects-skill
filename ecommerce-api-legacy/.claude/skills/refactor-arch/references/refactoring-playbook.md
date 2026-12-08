# Refactoring Playbook (Phase 3)

Concrete before/after transformations. Each recipe names the anti-patterns it fixes.
Examples alternate between Python/Flask and Node.js/Express — apply the same idea in any
stack. Apply recipes highest severity first; re-run the app after each big step.

---

## PB-01 — Extract configuration & secrets to a config module (AP-01, AP-11)

**Before**
```python
app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"
app.run(host="0.0.0.0", port=5000, debug=True)
```
**After** — `src/config/settings.py`
```python
import os, secrets

class Settings:
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)  # random per boot in dev
    DEBUG = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    HOST = os.environ.get("HOST", "127.0.0.1")
    PORT = int(os.environ.get("PORT", "5000"))
    DB_PATH = os.environ.get("DB_PATH", "loja.db")
    # CORS: restricted allow-list by default — never "*" as the fallback.
    CORS_ORIGINS = [o.strip() for o in os.environ.get(
        "CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",") if o.strip()]
```
```python
app.config.from_object(Settings)
CORS(app, origins=Settings.CORS_ORIGINS)
app.run(host=Settings.HOST, port=Settings.PORT, debug=Settings.DEBUG)
```
**CORS rule**: the *default* must be a short explicit list of known origins (local
frontend dev URLs). `*` must never be the fallback value in code nor the value in
`.env.example` — reading `"*"` from the environment by default is still AP-11. Opening to
every origin is a deliberate operator choice made in the real environment, not a default.
Node equivalent:
```js
// before: const config = { dbPass: "senha_super_secreta_prod_123", paymentGatewayKey: "pk_live_..." }
// after: src/config/settings.js
module.exports = Object.freeze({
  port: Number(process.env.PORT || 3000),
  paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY || '',   // no literal secret
  smtpUser: process.env.SMTP_USER || '',
  corsOrigins: (process.env.CORS_ORIGINS || 'http://localhost:3000').split(',').map(s => s.trim()).filter(Boolean),
});
// app.use(cors({ origin: settings.corsOrigins }))  — never cors() with no options
```
Add a `.env.example` listing the variables (no real values).

---

## PB-02 — Parameterized queries (AP-02)

**Before**
```python
cursor.execute("SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'")
cursor.execute("SELECT * FROM produtos WHERE nome LIKE '%" + termo + "%'")
```
**After**
```python
cursor.execute("SELECT * FROM usuarios WHERE email = ?", (email,))
cursor.execute("SELECT * FROM produtos WHERE nome LIKE ?", (f"%{termo}%",))
```
Dynamic filters: build the SQL from **fixed fragments** and collect values separately.
```python
clauses, params = ["1=1"], []
if categoria:
    clauses.append("categoria = ?"); params.append(categoria)
cursor.execute(f"SELECT * FROM produtos WHERE {' AND '.join(clauses)}", params)
```
Node: `db.get("SELECT * FROM users WHERE email = ?", [email])`.

---

## PB-03 — Split a God file/class by layer and domain (AP-03)

**Before** — `AppManager.js` holds DB creation, seeding, routes, checkout rules, reports.
```js
class AppManager {
  constructor() { this.db = new sqlite3.Database(':memory:'); }
  initDb() { /* CREATE TABLE + INSERT seeds */ }
  setupRoutes(app) { app.post('/api/checkout', (req, res) => { /* 50 lines */ }); }
}
```
**After**
```
src/database/connection.js     ← connection + schema + seed
src/models/courseModel.js      ← findActiveById()
src/models/enrollmentModel.js  ← create(), deleteByUser()
src/controllers/checkoutController.js ← checkout(req, res)
src/views/routes.js            ← router.post('/api/checkout', checkoutController.checkout)
src/app.js                     ← composition root
```
Procedure: (1) list every function with its responsibility tags (R/C/B/D/S/P/X/I from
project-analysis.md); (2) move D+B per entity into `models/`; (3) move C into
`controllers/`; (4) keep R in `views/`; (5) S into `database/`; X into `config/`; I into
`services/`; (6) delete the old file once nothing imports it.

---

## PB-04 — Allow-list serialization, masked logs (AP-04)

**Before**
```python
def to_dict(self):
    return {'id': self.id, 'email': self.email, 'password': self.password, ...}
```
```js
console.log(`Processando cartão ${cc} na chave ${config.paymentGatewayKey}`);
```
**After**
```python
PUBLIC_FIELDS = ("id", "name", "email", "role", "active", "created_at")

def to_dict(self):
    return {f: getattr(self, f) for f in PUBLIC_FIELDS} | {"created_at": str(self.created_at)}
```
```js
logger.info(`Processing card ****${card.slice(-4)}`);   // never log keys or full PANs
```
Health endpoints return status and counts only — never `secret_key`, `db_path`, `debug`.

---

## PB-05 — Guard or remove destructive admin endpoints (AP-05)

**Before**
```python
@app.route("/admin/query", methods=["POST"])
def executar_query():
    cursor.execute(request.get_json()["sql"])          # arbitrary SQL, no auth
```
**After** — middleware + scoped operation
```python
def require_admin(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        token = request.headers.get("X-Admin-Token", "")
        if not settings.ADMIN_TOKEN or not hmac.compare_digest(token, settings.ADMIN_TOKEN):
            raise ForbiddenError("Acesso restrito a administradores")
        return fn(*a, **kw)
    return wrapper

@bp.post("/admin/query")
@require_admin
def executar_query():
    return admin_controller.executar_query()   # controller only allows a single read-only SELECT
```
If the feature has no legitimate use, delete the endpoint and list it as an intentional
contract change.

### PB-05b — Protect the whole account route, not one field

A privilege-escalation finding is **not** fixed by guarding the `role` field alone. If the
route still lets an anonymous caller change the email or password of any account, the
attacker takes over an existing admin (`PUT /users/1 {"email": ..., "password": ...}`),
logs in as that admin and then sets whatever role they want.

**Before** — field-level guard only (still exploitable)
```python
def update_user(user_id):
    user = User.find_or_fail(user_id)
    fields = User.clean_update(request.get_json(), user)
    if 'role' in fields:            # only role is protected
        require_admin()
    user.update(fields)             # email/password of ANY user, no token needed
```
**After** — authenticate → authorize the target → field rules
```python
# middlewares/auth.py
def require_auth():
    user = current_user()           # from the signed bearer token
    if user is None:
        raise UnauthorizedError("Token inválido ou ausente")
    return user

def require_self_or_admin(target_id):
    user = require_auth()
    if user.id != target_id and not user.is_admin():
        raise ForbiddenError("Acesso negado")
    return user

# controllers/user_controller.py
ADMIN_ONLY_FIELDS = ("role", "active")

def update_user(user_id):
    actor = require_self_or_admin(user_id)          # whole route: 401 / 403 first
    user = User.find_or_fail(user_id)
    fields = User.clean_update(request.get_json(), user)
    if not actor.is_admin() and any(f in fields for f in ADMIN_ONLY_FIELDS):
        raise ForbiddenError("Acesso restrito a administradores")
    user.update(fields)
```
Rules:
- Apply the guard to **every** route that changes or deletes an account (update, delete,
  change password/email, activate/deactivate), not only to the one named in the finding.
- Check auth **before** reading/validating the body, so an anonymous caller always gets 401
  and learns nothing about the data.
- Public sign-up may stay open, but it must force the default role; any other role needs an
  admin token.
- Express equivalent: `router.put('/api/users/:id', requireAuth, requireSelfOrAdmin, ...)`.

---

## PB-06 — Proper password hashing and real tokens (AP-06, AP-12)

**Before**
```python
self.password = hashlib.md5(pwd.encode()).hexdigest()
return {'token': 'fake-jwt-token-' + str(user.id)}
```
```js
function badCrypto(pwd) { let h = ""; for (...) h += Buffer.from(pwd).toString('base64').substring(0, 2); return h.substring(0, 10); }
```
**After**
```python
from werkzeug.security import generate_password_hash, check_password_hash
from itsdangerous import URLSafeTimedSerializer

self.password = generate_password_hash(pwd)
ok = check_password_hash(self.password, pwd)
token = URLSafeTimedSerializer(settings.SECRET_KEY, salt="auth").dumps({"uid": user.id})
```
```js
const crypto = require('crypto');
function hashPassword(pwd) {
  const salt = crypto.randomBytes(16).toString('hex');
  return `${salt}:${crypto.scryptSync(pwd, salt, 64).toString('hex')}`;
}
```
Login: fetch the user by email (parameterized), then verify the hash in code — never
`WHERE senha = ?`.

---

## PB-07 — Thin route → controller → model (AP-07)

**Before** — route does everything
```python
@task_bp.route('/tasks', methods=['POST'])
def create_task():
    data = request.get_json()
    if len(data['title']) < 3: return jsonify({'error': 'Título muito curto'}), 400
    if data.get('status') not in ['pending', 'in_progress', 'done', 'cancelled']: ...
    user = User.query.get(data['user_id']) ...
    task = Task(); task.title = ...; db.session.add(task); db.session.commit()
    print(f"Task criada: {task.id}")
    return jsonify(task.to_dict()), 201
```
**After**
```python
# routes/task_routes.py (view)
task_bp.post('/tasks')(task_controller.create_task)

# controllers/task_controller.py
def create_task():
    payload = task_validator.validate_create(request.get_json(silent=True))
    task = Task.create(payload)                 # model handles persistence + rules
    return jsonify(task.to_dict()), 201

# models/task.py
@classmethod
def create(cls, fields):
    task = cls(**fields)
    db.session.add(task)
    db.session.commit()
    return task
```
Side effects (`print("ENVIANDO EMAIL ...")`) move to `services/notification_service`, called
by the controller.

---

## PB-08 — Dependency injection & no global mutable state (AP-08, AP-09)

**Before**
```js
let globalCache = {};
function logAndCache(key, data) { globalCache[key] = data; }
class AppManager { constructor() { this.db = new sqlite3.Database(':memory:'); } }
```
**After**
```js
// src/services/cache.js
class InMemoryCache {
  #store = new Map();
  set(key, value) { this.#store.set(key, value); }
  get(key) { return this.#store.get(key); }
}
module.exports = { InMemoryCache };

// src/app.js (composition root)
const db = await createDatabase(settings);
const cache = new InMemoryCache();
const checkoutController = makeCheckoutController({ db, cache, paymentGateway });
```
Python: an app factory (`create_app()`) creates the connection and stores it on the app
(`app.extensions` / `g` / `teardown_appcontext`) instead of `global db_connection`.

---

## PB-09 — Transactions & referential cleanup (AP-10)

**Before**
```python
cursor.execute("INSERT INTO pedidos ...")
for item in itens:
    cursor.execute("INSERT INTO itens_pedido ...")
    cursor.execute("UPDATE produtos SET estoque = estoque - ...")
db.commit()      # a failure halfway leaves a pedido without items
```
**After**
```python
with transaction(db) as cur:                 # BEGIN … COMMIT / ROLLBACK on error
    cur.execute("INSERT INTO pedidos (usuario_id, status, total) VALUES (?, 'pendente', ?)", (uid, total))
    pedido_id = cur.lastrowid
    cur.executemany("INSERT INTO itens_pedido (...) VALUES (?, ?, ?, ?)", rows)
    cur.executemany("UPDATE produtos SET estoque = estoque - ? WHERE id = ?", stock_rows)
```
```js
// delete user + dependants atomically
await db.transaction(async (tx) => {
  await tx.run('DELETE FROM payments WHERE enrollment_id IN (SELECT id FROM enrollments WHERE user_id = ?)', [id]);
  await tx.run('DELETE FROM enrollments WHERE user_id = ?', [id]);
  await tx.run('DELETE FROM users WHERE id = ?', [id]);
});
```

---

## PB-10 — Kill N+1 queries (AP-13)

**Before**
```python
for row in pedidos:
    cursor2.execute("SELECT * FROM itens_pedido WHERE pedido_id = " + str(row["id"]))
    for item in cursor2.fetchall():
        cursor3.execute("SELECT nome FROM produtos WHERE id = " + str(item["produto_id"]))
```
**After** — one JOIN, group in memory
```python
rows = cur.execute("""
    SELECT p.*, i.produto_id, i.quantidade, i.preco_unitario, pr.nome AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
    ORDER BY p.id""").fetchall()
```
ORM: `Task.query.options(joinedload(Task.user), joinedload(Task.category))`.
Counters: `SELECT status, COUNT(*) FROM tasks GROUP BY status` instead of one query per
status.

---

## PB-11 — Remove duplication (AP-14)

**Before** — the overdue rule copy-pasted in 5 routes
```python
if t.due_date:
    if t.due_date < datetime.utcnow():
        if t.status != 'done' and t.status != 'cancelled':
            task_data['overdue'] = True
```
**After** — one model method, reused
```python
CLOSED_STATUSES = ("done", "cancelled")

def is_overdue(self, now=None):
    now = now or utcnow()
    return bool(self.due_date and self.due_date < now and self.status not in CLOSED_STATUSES)
```
Same for row→dict mapping: one `_row_to_produto(row)` helper per model.

---

## PB-12 — Replace deprecated APIs (AP-15)

**Before**
```python
created_at = db.Column(db.DateTime, default=datetime.utcnow)
user = User.query.get(user_id)
```
```js
const buf = new Buffer(pwd);
app.del('/api/users/:id', handler);
```
**After**
```python
def utcnow():                      # naive UTC, keeps SQLite comparisons working
    return datetime.now(timezone.utc).replace(tzinfo=None)

created_at = db.Column(db.DateTime, default=utcnow)
user = db.session.get(User, user_id)
```
```js
const buf = Buffer.from(pwd);
router.delete('/api/users/:id', handler);
```

---

## PB-13 — Centralized validation (AP-16)

**Before** — create validates price, update forgets; `request.get_json()` may be `None`.
**After**
```python
VALID_CATEGORIES = ("informatica", "moveis", "vestuario", "geral", "eletronicos", "livros")

def validate_produto(data):
    if not data:
        raise ValidationError("Dados inválidos")
    for field, label in (("nome", "Nome"), ("preco", "Preço"), ("estoque", "Estoque")):
        if field not in data:
            raise ValidationError(f"{label} é obrigatório")
    if data["preco"] < 0:
        raise ValidationError("Preço não pode ser negativo")
    ...
    return {...}   # normalized payload
```
Both `criar_produto` and `atualizar_produto` call `validate_produto`.

---

## PB-14 — Central error handler + logger (AP-17, AP-19)

**Before**
```python
def listar_produtos():
    try:
        ...
    except Exception as e:
        print("ERRO: " + str(e))
        return jsonify({"erro": str(e)}), 500
```
**After**
```python
# middlewares/error_handler.py
def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(err):
        return jsonify({"erro": err.message, "sucesso": False}), err.status_code

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        logger.exception("Unhandled error")
        return jsonify({"erro": "Erro interno do servidor"}), 500
```
```js
// middlewares/errorHandler.js
module.exports = (err, req, res, next) => {
  const status = err.statusCode || 500;
  if (status === 500) logger.error(err);
  res.status(status).json({ error: status === 500 ? 'Erro interno' : err.message });
};
```
Controllers no longer contain try/except; they raise domain errors. `print` → `logging`.

---

## PB-15 — Callbacks → async/await (AP-18)

**Before**
```js
db.get(sqlA, [a], (err, x) => {
  db.get(sqlB, [b], (err, y) => {
    db.run(sqlC, [c], function (err) { res.json({ id: this.lastID }); });
  });
});
```
**After**
```js
// database/connection.js — promisified helpers
const get = (sql, params = []) => new Promise((ok, ko) => db.get(sql, params, (e, row) => (e ? ko(e) : ok(row))));
const run = (sql, params = []) => new Promise((ok, ko) => db.run(sql, params, function (e) { e ? ko(e) : ok({ lastID: this.lastID, changes: this.changes }); }));

// controller
const course = await courseModel.findActiveById(courseId);
const user = await userModel.findByEmail(email);
const { lastID } = await enrollmentModel.create(user.id, course.id);
```
Wrap async handlers so rejections reach the error middleware:
`const asyncHandler = (fn) => (req, res, next) => fn(req, res, next).catch(next);`

---

## PB-16 — Named constants & meaningful names (AP-20, AP-21)

**Before**
```python
if faturamento > 10000: desconto = faturamento * 0.1
elif faturamento > 5000: desconto = faturamento * 0.05
```
```js
let u = req.body.usr; let e = req.body.eml; let cid = req.body.c_id; let cc = req.body.card;
```
**After**
```python
DISCOUNT_TIERS = ((10000, 0.10), (5000, 0.05), (1000, 0.02))   # (faturamento mínimo, taxa)

def calcular_desconto(faturamento):
    return next((faturamento * taxa for minimo, taxa in DISCOUNT_TIERS if faturamento > minimo), 0)
```
```js
const { usr: name, eml: email, pwd: password, c_id: courseId, card: cardNumber } = req.body;  // contract kept, names fixed
```

---

## PB-17 — Remove dead code, flatten conditionals (AP-22, AP-23)

**Before**
```python
import os, sys, json, datetime        # only datetime used
def is_admin(self):
    if self.role == 'admin':
        return True
    else:
        return False
if type(tags) == list: ...
```
**After**
```python
from datetime import datetime
def is_admin(self):
    return self.role == "admin"
if isinstance(tags, list): ...
```


