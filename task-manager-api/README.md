# task-manager-api

API de Task Manager em Python/Flask usada como entrada do desafio `refactor-arch`. Diferente dos outros projetos, este já possui alguma separação de camadas (`models/`, `routes/`, `services/`, `utils/`), mas ainda contém problemas arquiteturais e de qualidade.

## Como rodar

```bash
pip install -r requirements.txt
python seed.py
python app.py
```

A aplicação sobe em `http://localhost:5000`. O `seed.py` popula o banco SQLite (`tasks.db`) com usuários, categorias e tasks de exemplo — **rode-o antes do primeiro boot**, caso contrário os endpoints vão retornar listas vazias.

## Estrutura (MVC)

```
app.py               launcher (python app.py)
application.py       composition root — create_app()
config/settings.py   variáveis de ambiente (veja .env.example)
models/              dados + regras de negócio (Task, User, Category)
controllers/         fluxo de cada request
routes/              blueprints finos (URL → controller)
middlewares/         auth (token Bearer) + tratamento central de erros
services/            auth_service (tokens assinados)
utils/               datas e erros de domínio
```

## Autenticação

`POST /login` devolve um `token` assinado. Envie-o como `Authorization: Bearer <token>`.
`PUT`/`DELETE /users/<id>` exigem token do próprio usuário ou de um admin; só admins
alteram `role`/`active` ou criam usuários com role diferente de `user`.

Configure `SECRET_KEY` (veja `.env.example`); sem ela, uma chave aleatória é gerada a cada boot.

<!-- generated with AI -->
*generated with AI*
