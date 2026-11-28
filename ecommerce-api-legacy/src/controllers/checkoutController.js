const { ValidationError } = require('../errors');

const CARD_PATTERN = /^\d{4,19}$/;
const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+$/;

// Maps the public field names (usr, eml, pwd, c_id, card) to clear internal names.
function parseCheckout(body = {}) {
    const { usr: name, eml: email, pwd: password, c_id: rawCourseId, card: cardNumber } = body;
    if (!name || !email || !rawCourseId || !cardNumber) throw new ValidationError();

    const courseId = Number(rawCourseId);
    if (typeof name !== 'string' || typeof email !== 'string' || !EMAIL_PATTERN.test(email)) throw new ValidationError();
    if (!Number.isInteger(courseId) || courseId <= 0) throw new ValidationError();
    if (typeof cardNumber !== 'string' || !CARD_PATTERN.test(cardNumber)) throw new ValidationError();
    if (password !== undefined && typeof password !== 'string') throw new ValidationError();

    return { name, email, password, courseId, cardNumber };
}

function createCheckoutController({ checkoutService }) {
    return {
        async checkout(req, res) {
            const enrollmentId = await checkoutService.checkout(parseCheckout(req.body));
            res.status(200).json({ msg: 'Sucesso', enrollment_id: enrollmentId });
        },
    };
}

module.exports = { createCheckoutController };
