const { PAYMENT_STATUS } = require('../models/paymentModel');

// Fake gateway: cards starting with this prefix are approved.
const APPROVED_CARD_PREFIX = '4';

function createPaymentGateway({ apiKey, logger }) {
    return {
        // Never log the API key or the full card number.
        charge(cardNumber, amount) {
            logger.info(`Processando cartão ****${cardNumber.slice(-4)} (valor ${amount})`);
            if (!apiKey) logger.warn('PAYMENT_GATEWAY_KEY não configurada (gateway simulado)');
            return cardNumber.startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
        },
    };
}

module.exports = { createPaymentGateway };
