const express = require('express');
const { createDatabase, initSchema, seed } = require('./database/connection');
const { createUserModel } = require('./models/userModel');
const { createCourseModel } = require('./models/courseModel');
const { createEnrollmentModel } = require('./models/enrollmentModel');
const { createPaymentModel } = require('./models/paymentModel');
const { createAuditLogModel } = require('./models/auditLogModel');
const { createFinancialReportModel } = require('./models/financialReportModel');
const { createLogger } = require('./services/logger');
const { hashPassword } = require('./services/passwordHasher');
const { createPaymentGateway } = require('./services/paymentGateway');
const { createCheckoutService } = require('./services/checkoutService');
const { createCheckoutController } = require('./controllers/checkoutController');
const { createReportController } = require('./controllers/reportController');
const { createUserController } = require('./controllers/userController');
const { createRequireAdmin } = require('./middlewares/requireAdmin');
const { createErrorHandler } = require('./middlewares/errorHandler');
const { createRoutes } = require('./views/routes');

// Composition root: builds every dependency and wires them into the Express app.
async function createApp(settings) {
    const logger = createLogger(settings.logLevel);

    const db = await createDatabase(settings.databaseFile);
    await initSchema(db);
    await seed(db, { hashPassword });

    const users = createUserModel(db);
    const courses = createCourseModel(db);
    const enrollments = createEnrollmentModel(db);
    const payments = createPaymentModel(db);
    const auditLogs = createAuditLogModel(db);
    const financialReport = createFinancialReportModel(db);

    const paymentGateway = createPaymentGateway({ apiKey: settings.paymentGatewayKey, logger });
    const checkoutService = createCheckoutService({
        db, users, courses, enrollments, payments, auditLogs, paymentGateway, hashPassword,
    });

    if (!settings.adminToken) logger.warn('ADMIN_TOKEN não configurado: rotas admin bloqueadas');

    const app = express();
    app.use(express.json());
    app.use(createRoutes({
        checkoutController: createCheckoutController({ checkoutService }),
        reportController: createReportController({ financialReport }),
        userController: createUserController({ users }),
        requireAdmin: createRequireAdmin(settings.adminToken),
    }));
    app.use(createErrorHandler(logger));

    return { app, logger };
}

module.exports = { createApp };
