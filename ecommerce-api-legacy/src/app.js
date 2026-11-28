const settings = require('./config/settings');
const { createApp } = require('./server');

createApp(settings)
    .then(({ app, logger }) => {
        app.listen(settings.port, () => logger.info(`LMS API rodando na porta ${settings.port}...`));
    })
    .catch((err) => {
        console.error('Falha ao iniciar a aplicação', err);
        process.exit(1);
    });
