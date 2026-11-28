// Only place that reads environment variables.
module.exports = Object.freeze({
    port: Number(process.env.PORT || 3000),
    databaseFile: process.env.DB_FILE || ':memory:',
    // Secrets: no literal defaults. Empty admin token = admin endpoints disabled.
    adminToken: process.env.ADMIN_TOKEN || '',
    paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY || '',
    logLevel: process.env.LOG_LEVEL || 'info',
});
