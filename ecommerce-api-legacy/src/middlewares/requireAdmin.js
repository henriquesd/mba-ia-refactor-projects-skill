const crypto = require('crypto');
const { UnauthorizedError } = require('../errors');

// Checks the X-Admin-Token header. With no ADMIN_TOKEN configured, admin routes stay closed.
function createRequireAdmin(adminToken) {
    const expected = Buffer.from(adminToken);
    return (req, res, next) => {
        const given = Buffer.from(req.get('X-Admin-Token') || '');
        const valid = expected.length > 0
            && given.length === expected.length
            && crypto.timingSafeEqual(given, expected);
        next(valid ? undefined : new UnauthorizedError());
    };
}

module.exports = { createRequireAdmin };
