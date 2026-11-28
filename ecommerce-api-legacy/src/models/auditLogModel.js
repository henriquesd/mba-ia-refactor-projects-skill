function createAuditLogModel(db) {
    return {
        async record(action, conn = db) {
            await conn.run("INSERT INTO audit_logs (action, created_at) VALUES (?, datetime('now'))", [action]);
        },
    };
}

module.exports = { createAuditLogModel };
