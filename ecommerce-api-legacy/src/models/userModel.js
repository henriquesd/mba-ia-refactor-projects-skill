const { NotFoundError } = require('../errors');

function createUserModel(db) {
    return {
        findByEmail(email, conn = db) {
            return conn.get("SELECT id FROM users WHERE email = ?", [email]);
        },

        async create({ name, email, passwordHash }, conn = db) {
            const { lastID } = await conn.run(
                "INSERT INTO users (name, email, pass) VALUES (?, ?, ?)",
                [name, email, passwordHash],
            );
            return lastID;
        },

        // Removes the user and their enrollments/payments in one transaction.
        deleteWithDependants(id) {
            return db.transaction(async (tx) => {
                const { changes } = await tx.run("DELETE FROM users WHERE id = ?", [id]);
                if (changes === 0) throw new NotFoundError('Usuário não encontrado');
                await tx.run("DELETE FROM payments WHERE enrollment_id IN (SELECT id FROM enrollments WHERE user_id = ?)", [id]);
                await tx.run("DELETE FROM enrollments WHERE user_id = ?", [id]);
            });
        },
    };
}

module.exports = { createUserModel };
