const { NotFoundError, PaymentDeclinedError, ValidationError } = require('../errors');
const { PAYMENT_STATUS } = require('../models/paymentModel');

function createCheckoutService({ db, users, courses, enrollments, payments, auditLogs, paymentGateway, hashPassword }) {
    return {
        // Charges the card, then creates user (if new), enrollment, payment and audit
        // log atomically. Returns the new enrollment id.
        async checkout({ name, email, password, courseId, cardNumber }) {
            const course = await courses.findActiveById(courseId);
            if (!course) throw new NotFoundError('Curso não encontrado');

            const existingUser = await users.findByEmail(email);
            if (!existingUser && !password) throw new ValidationError('Senha obrigatória para novo usuário');

            const status = paymentGateway.charge(cardNumber, course.price);
            if (status !== PAYMENT_STATUS.PAID) throw new PaymentDeclinedError();

            return db.transaction(async (tx) => {
                const userId = existingUser
                    ? existingUser.id
                    : await users.create({ name, email, passwordHash: hashPassword(password) }, tx);
                const enrollmentId = await enrollments.create(userId, course.id, tx);
                await payments.create(enrollmentId, course.price, status, tx);
                await auditLogs.record(`Checkout curso ${course.id} por ${userId}`, tx);
                return enrollmentId;
            });
        },
    };
}

module.exports = { createCheckoutService };
