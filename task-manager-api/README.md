# task-manager-api

API de Task Manager em Python/Flask usada como entrada do desafio `refactor-arch`. Diferente dos outros projetos, este já possui alguma separação de camadas (`models/`, `routes/`, `services/`, `utils/`), mas ainda contém problemas arquiteturais e de qualidade.

## Como rodar

```bash
pip install -r requirements.txt
python seed.py
python app.py
```

A aplicação sobe em `http://localhost:5000`. O `seed.py` popula o banco SQLite (`tasks.db`) com usuários, categorias e tasks de exemplo — **rode-o antes do primeiro boot**, caso contrário os endpoints vão retornar listas vazias.

## Configuração e autenticação

- Configuração vem de variáveis de ambiente (veja `.env.example`; um arquivo `.env` é lido automaticamente).
- `POST /login` devolve um token assinado. Envie-o como `Authorization: Bearer <token>`.
- `PUT /users/<id>` e `DELETE /users/<id>` exigem token do próprio usuário ou de um admin. Só admins mudam `role`/`active`.
- `POST /users` com `role` diferente de `user` exige token de admin.
- As senhas agora usam hash seguro. Bancos antigos (hash MD5) precisam rodar `python seed.py` de novo.

## Estrutura

`app.py` (launcher) → `app_factory.py` (composition root) → `routes/` (URLs) → `controllers/` (fluxo e validação) → `models/` (regras e dados). Também: `config/`, `middlewares/` (auth, erros), `services/` (tokens), `utils/` (erros de domínio, datas).
