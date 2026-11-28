const sqlite3 = require('sqlite3');

const SCHEMA = [
    "CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, email TEXT, pass TEXT)",
    "CREATE TABLE courses (id INTEGER PRIMARY KEY, title TEXT, price REAL, active INTEGER)",
    "CREATE TABLE enrollments (id INTEGER PRIMARY KEY, user_id INTEGER, course_id INTEGER)",
    "CREATE TABLE payments (id INTEGER PRIMARY KEY, enrollment_id INTEGER, amount REAL, status TEXT)",
    "CREATE TABLE audit_logs (id INTEGER PRIMARY KEY, action TEXT, created_at DATETIME)",
];

function openDatabase(filename) {
    return new Promise((resolve, reject) => {
        const db = new sqlite3.Database(filename, (err) => (err ? reject(err) : resolve(db)));
    });
}

// Promise-based wrapper around one sqlite3 connection.
async function createDatabase(filename) {
    const raw = await openDatabase(filename);
    let queue = Promise.resolve();

    const db = {
        get: (sql, params = []) => new Promise((resolve, reject) =>
            raw.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)))),
        all: (sql, params = []) => new Promise((resolve, reject) =>
            raw.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)))),
        run: (sql, params = []) => new Promise((resolve, reject) =>
            raw.run(sql, params, function (err) {
                if (err) return reject(err);
                resolve({ lastID: this.lastID, changes: this.changes });
            })),

        // Runs fn inside BEGIN/COMMIT, rolls back on error. Transactions are queued
        // because a single connection cannot nest them.
        transaction(fn) {
            const result = queue.then(async () => {
                await db.run('BEGIN');
                try {
                    const value = await fn(db);
                    await db.run('COMMIT');
                    return value;
                } catch (err) {
                    await db.run('ROLLBACK');
                    throw err;
                }
            });
            queue = result.catch(() => {});
            return result;
        },

        close: () => new Promise((resolve, reject) => raw.close((err) => (err ? reject(err) : resolve()))),
    };

    return db;
}

async function initSchema(db) {
    for (const statement of SCHEMA) await db.run(statement);
}

async function seed(db, { hashPassword }) {
    await db.transaction(async (tx) => {
        await tx.run("INSERT INTO users (name, email, pass) VALUES (?, ?, ?)", ['Leonan', 'leonan@fullcycle.com.br', hashPassword('123')]);
        await tx.run("INSERT INTO courses (title, price, active) VALUES ('Clean Architecture', 997.00, 1), ('Docker', 497.00, 1)");
        await tx.run("INSERT INTO enrollments (user_id, course_id) VALUES (1, 1)");
        await tx.run("INSERT INTO payments (enrollment_id, amount, status) VALUES (1, 997.00, 'PAID')");
    });
}

module.exports = { createDatabase, initSchema, seed };
