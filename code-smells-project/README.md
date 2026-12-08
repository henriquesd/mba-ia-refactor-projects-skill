# code-smells-project

API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

A aplicação sobe em `http://127.0.0.1:5000`. O banco SQLite (`loja.db`) é criado automaticamente no primeiro boot, já com produtos e usuários de exemplo.

Configuração por variáveis de ambiente (veja `.env.example`). Para usar o admin, defina
`SEED_ADMIN_PASSWORD` antes do primeiro boot e faça login com `admin@loja.com`.
Contas de demonstração (clientes): `joao@email.com` / `123456`, `maria@email.com` / `senha123`.

`POST /login` devolve um `token`. Envie `Authorization: Bearer <token>` (de um admin) para
`POST /admin/reset-db` e `POST /admin/query` (apenas `SELECT`).

## Estrutura

```
app.py                 # lançador: python app.py
src/app.py             # create_app(): monta a aplicação
src/config/            # settings a partir do ambiente
src/database/          # conexão, schema, seed, conexão por requisição
src/models/            # regras de negócio + SQL parametrizado
src/controllers/       # fluxo de cada endpoint
src/views/routes.py    # URLs → controllers
src/middlewares/       # erros centralizados, autenticação
src/services/          # senhas, tokens, notificações
```

---
