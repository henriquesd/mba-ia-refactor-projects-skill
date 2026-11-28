const LEVELS = { error: 0, warn: 1, info: 2 };

function createLogger(level = 'info') {
    const threshold = LEVELS[level] ?? LEVELS.info;
    const log = (name, writer) => (...args) => {
        if (LEVELS[name] <= threshold) writer(`[${name.toUpperCase()}]`, ...args);
    };
    return {
        error: log('error', console.error),
        warn: log('warn', console.warn),
        info: log('info', console.log),
    };
}

module.exports = { createLogger };
