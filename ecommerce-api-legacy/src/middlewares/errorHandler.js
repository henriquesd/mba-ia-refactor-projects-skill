const { AppError } = require('../errors');

// Error bodies stay plain text, like the original API.
function createErrorHandler(logger) {
    // eslint-disable-next-line no-unused-vars
    return (err, req, res, next) => {
        if (err instanceof AppError) return res.status(err.statusCode).send(err.message);

        // Malformed JSON and other client errors raised by Express itself.
        const status = err.status || err.statusCode;
        if (status >= 400 && status < 500) return res.status(status).send('Bad Request');

        logger.error(err);
        res.status(500).send('Erro interno');
    };
}

module.exports = { createErrorHandler };
