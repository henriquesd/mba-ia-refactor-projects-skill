# task-manager-api

API de Task Manager em Python/Flask usada como entrada do desafio `refactor-arch`. Diferente dos outros projetos, este já possui alguma separação de camadas (`models/`, `routes/`, `services/`, `utils/`), mas ainda contém problemas arquiteturais e de qualidade.

## Como rodar

```bash
pip install -r requirements.txt
python seed.py
python app.py
```

A aplicação sobe em `http://localhost:5000`. O `seed.py` popula o banco SQLite (`tasks.db`) com usuários, categorias e tasks de exemplo — **rode-o antes do primeiro boot**, caso contrário os endpoints vão retornar listas vazias.

## Configuração

As configurações vêm de variáveis de ambiente (ou de um arquivo `.env`; veja `.env.example`).

- `SECRET_KEY`: sem ela, uma chave aleatória é gerada a cada boot, e os tokens de login deixam de valer quando o servidor reinicia.
- `HOST` / `PORT` / `FLASK_DEBUG`: o padrão é `127.0.0.1:5000` com debug desligado. Use `HOST=0.0.0.0` para expor na rede.
- `SMTP_*`: os emails de notificação ficam desligados enquanto `SMTP_HOST` estiver vazio.

As senhas agora são guardadas com hash `scrypt` (werkzeug). Um banco criado antes desta mudança tem hashes MD5: **rode `python seed.py` de novo**.

Para definir `role` diferente de `user` (em `POST /users` ou `PUT /users/<id>`), é preciso enviar `Authorization: Bearer <token>`, com o token de um admin retornado por `POST /login`.

<!-- generated with AI (seção "Configuração") -->
