const { ValidationError } = require('../errors');

function createUserController({ users }) {
    return {
        async remove(req, res) {
            const id = Number(req.params.id);
            if (!Number.isInteger(id) || id <= 0) throw new ValidationError();

            await users.deleteWithDependants(id);
            res.send('Usuário deletado');
        },
    };
}

module.exports = { createUserController };
