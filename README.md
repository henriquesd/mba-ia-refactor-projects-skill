# Desafio MBA — Skill `refactor-arch`: Auditoria e Refatoração Arquitetural Automatizada

Fork de [devfullcycle/mba-ia-refactor-projects-skill](https://github.com/devfullcycle/mba-ia-refactor-projects-skill).
O enunciado original do desafio está no repositório base.

Este repositório entrega:

| Entregável | Onde |
|---|---|
| Skill completa (SKILL.md + 5 arquivos de referência) | `*/.claude/skills/refactor-arch/` (cópia idêntica nos 3 projetos) |
| Código refatorado para MVC (saída da Fase 3) | `code-smells-project/`, `ecommerce-api-legacy/`, `task-manager-api/` |
| Relatórios de auditoria (saída da Fase 2) | `reports/audit-project-1.md`, `reports/audit-project-2.md`, `reports/audit-project-3.md` |
| Saída da Fase 3 (estrutura nova + validação) | `reports/logs/phase3-project-{1,2,3}.md` |
| Screenshots da skill rodando | `prints/` |

Ferramenta usada: **Claude Code** (skills em `.claude/skills/`). O código refatorado e os relatórios são a saída direta de `claude "/refactor-arch"` rodando em cada projeto original, numa sessão nova, com a resposta `y` na confirmação da Fase 2.

---

## A) Análise Manual

Antes de escrever a skill, li o código dos três projetos e anotei os problemas. A lista abaixo é o recorte com maior impacto; os relatórios em `reports/` têm a lista completa, com linhas exatas.

### Projeto 1 — `code-smells-project` (Python/Flask, API de e-commerce)

| # | Severidade | Problema | Onde | Por que importa |
|---|---|---|---|---|
| 1 | CRITICAL | SQL Injection — todas as queries montadas por concatenação | `models.py:28, 47-50, 109-111, 289-297…` | `POST /login` com `' OR '1'='1` loga como Admin (confirmado: HTTP 200 no baseline). |
| 2 | CRITICAL | Endpoints admin sem autenticação: `/admin/query` executa SQL arbitrário, `/admin/reset-db` apaga tudo | `app.py:47-78` | Qualquer cliente destrói ou lê o banco inteiro. |
| 3 | CRITICAL | Credenciais hardcoded e vazadas (`SECRET_KEY` no código e devolvida pelo `/health`) | `app.py:7`, `controllers.py:289` | Segredo exposto a qualquer cliente anônimo. |
| 4 | CRITICAL | Senhas em texto puro, devolvidas em `GET /usuarios` | `models.py:83, 99, 122-131` | Vazamento direto das senhas dos clientes. |
| 5 | HIGH | Conexão SQLite global compartilhada entre threads (`check_same_thread=False`) e pedido criado sem transação | `database.py:4-11`, `models.py:133-169` | Corrida entre requisições, pedido sem itens / estoque inconsistente. |
| 6 | MEDIUM | N+1: para cada pedido uma query de itens e para cada item uma query de produto | `models.py:171-233` | 1 + N + N·M queries por listagem. |
| 7 | MEDIUM | Validação inconsistente (update de produto não valida categoria; `dados.get` em `None` vira 500) | `controllers.py:64-96, 167-171` | Dados inválidos e erros 500 no lugar de 400. |
| 8 | LOW | Magic numbers nas faixas de desconto (`10000`, `0.1`, `5000`…) | `models.py:256-262` | Regra de negócio escondida. |
| 9 | LOW | Imports não usados (`sqlite3`, `os`) | `models.py:2`, `database.py:2` | Ruído. |

### Projeto 2 — `ecommerce-api-legacy` (Node.js/Express, LMS com checkout)

| # | Severidade | Problema | Onde | Por que importa |
|---|---|---|---|---|
| 1 | CRITICAL | Chave *live* do gateway e senha de banco hardcoded | `src/utils.js:1-7` | Quem lê o repo pode cobrar cartões em nome da empresa. |
| 2 | CRITICAL | Número completo do cartão + chave do gateway no log | `src/AppManager.js:45` | Violação de PCI-DSS. |
| 3 | CRITICAL | "Hash" de senha reversível (`badCrypto`) e senha padrão `123456` quando `pwd` falta | `src/utils.js:17-23`, `src/AppManager.js:68` | Contas criadas com senha conhecida. |
| 4 | CRITICAL | God class `AppManager` (DB, schema, seed, rotas, pagamento, relatório) | `src/AppManager.js:1-141` | Nada testável isoladamente. |
| 5 | HIGH | Checkout não atômico; `DELETE /users` deixa matrículas e pagamentos órfãos | `src/AppManager.js:50-72, 131-137` | Dados sujos (a própria resposta admite). |
| 6 | HIGH | Estado global mutável (`globalCache`, `totalRevenue`) | `src/utils.js:9-15` | Vazamento de memória e estado compartilhado. |
| 7 | MEDIUM | N+1 no relatório financeiro + callback hell com contadores manuais | `src/AppManager.js:83-128` | Lento e frágil; um erro derruba o processo. |
| 8 | MEDIUM | Erros de callback ignorados, sem middleware de erro | `src/AppManager.js:57, 92, 104-106, 133` | `enrollments.length` em `undefined` → crash. |
| 9 | LOW | Nomes crípticos (`u`, `e`, `p`, `cid`, `cc`) | `src/AppManager.js:29-33` | Leitura difícil. |
| 10 | LOW | Magic strings (`"4"` aprova cartão, `'PAID'`/`'DENIED'` repetidos) | `src/AppManager.js:46, 108` | Regras escondidas. |

### Projeto 3 — `task-manager-api` (Python/Flask, Task Manager parcialmente organizado)

| # | Severidade | Problema | Onde | Por que importa |
|---|---|---|---|---|
| 1 | CRITICAL | Rotas de conta sem autenticação: `PUT /users/<id>` troca email/senha/role de qualquer conta e `DELETE /users/<id>` está aberto | `routes/user_routes.py:92-151` | Sem token, `PUT /users/1` troca email e senha do admin do seed; o atacante entra como admin e define o role que quiser. |
| 2 | CRITICAL | `User.to_dict()` devolve o hash da senha em 4 endpoints | `models/user.py:16-25` | Qualquer cliente coleta hashes. |
| 3 | CRITICAL | MD5 sem salt para senhas | `models/user.py:27-32` | Quebrável com rainbow tables. |
| 4 | CRITICAL | `SECRET_KEY` e senha SMTP hardcoded | `app.py:13`, `services/notification_service.py:7-10` | Segredos no repositório. |
| 5 | HIGH | Token de login falso (`'fake-jwt-token-' + id`) | `routes/user_routes.py:207-211` | Forjável por qualquer um. |
| 6 | HIGH | Rotas "gordas" e nenhuma camada de controller; CRUD de categorias dentro de `report_routes.py` | `routes/*.py` | As pastas existem, mas as camadas não. |
| 7 | MEDIUM | N+1 (`User.query.get` por task, `len(u.tasks)` por usuário, 12 `COUNT`s separados) | `routes/task_routes.py:41-57`, `routes/report_routes.py:15-61` | Dezenas de queries por request. |
| 8 | MEDIUM | APIs deprecated: `datetime.utcnow()` (Python 3.12) e `Query.get()` (SQLAlchemy 2.x) | 30+ locais | O próprio `seed.py` já emitia `DeprecationWarning`. |
| 9 | MEDIUM | Regra "task atrasada" copiada 6× apesar de existir `Task.is_overdue()` | `routes/task_routes.py:30-39…` | Correções divergentes. |
| 10 | LOW | Imports não usados (`os, sys, json, time…`) e helpers/constantes nunca usados | `app.py:7`, `utils/helpers.py` | Ruído; parece haver validação central, mas não há. |
| 11 | LOW | `if x: return True else: return False`, `type(x) == list` | `models/task.py:38-60`, `models/user.py:34-38` | Leitura lenta. |

---

## B) Construção da Skill

### Estrutura

```
.claude/skills/refactor-arch/
├── SKILL.md                              # o "prompt": 3 fases, regras e guardrails
└── references/
    ├── project-analysis.md               # Fase 1 — detecção de linguagem/framework/DB/domínio/arquitetura
    ├── anti-patterns-catalog.md          # Fase 2 — 23 anti-patterns com sinais e severidade fixa
    ├── report-template.md                # Fase 2 — formato exato do relatório
    ├── mvc-guidelines.md                 # Fase 3 — layout MVC alvo e regras de cada camada
    └── refactoring-playbook.md           # Fase 3 — 17 receitas antes/depois
```

### Decisões de design

- **SKILL.md é só o fluxo.** Ele diz *o que* fazer e *quando* ler cada referência; o conhecimento fica nos arquivos de referência. Assim o SKILL.md fica curto e as referências podem crescer sem poluir o contexto (cada fase só carrega o que precisa).
- **Fases com portões.** Fases 1 e 2 são somente leitura. A Fase 2 termina obrigatoriamente com `Proceed with refactoring (Phase 3)? [y/n]` e qualquer resposta que não seja um "sim" explícito encerra a execução.
- **Baseline antes de mexer.** A Fase 3 começa subindo a aplicação original e gravando status + formato de resposta de cada endpoint. Esse baseline vira o contrato para a validação final — "funciona" passa a ser verificável, não opinião.
- **Severidade fixa no catálogo.** O agente não inventa severidade: cada anti-pattern tem uma só, alinhada à escala do enunciado (CRITICAL = segurança/God class, HIGH = MVC/SOLID, MEDIUM = performance/duplicação/validação, LOW = legibilidade).
- **Mudanças de contrato explícitas.** Só são permitidas mudanças por segurança (ex.: parar de devolver senha) ou correção (ex.: 404 em vez de 200 para recurso inexistente), e a skill é obrigada a listá-las no resumo final.
- **Evidência obrigatória.** Todo finding precisa de `arquivo:linha` verificado relendo o arquivo; o template mostra um exemplo bom e um ruim.

### Anti-patterns no catálogo (23) e por quê

| Severidade | Anti-patterns | Motivo da escolha |
|---|---|---|
| CRITICAL (6) | Credenciais hardcoded, SQL injection, God class, exposição de dados sensíveis, endpoint admin desprotegido, armazenamento de senha inseguro | Todos apareceram na análise manual e são exploráveis sem esforço. |
| HIGH (6) | Fat controller/route, acoplamento sem DI, estado global mutável, escrita não atômica/dados órfãos, config de runtime insegura (debug), token falso | Violações de MVC/SOLID e de integridade que travam manutenção e testes. |
| MEDIUM (7) | N+1, duplicação, **APIs deprecated**, validação ausente, tratamento de erro espalhado, callback hell, `print` como log | Performance e padronização; callback hell cobre o caso Node. |
| LOW (4) | Magic numbers, nomes ruins, código morto, condicionais verbosas | Legibilidade. |

O catálogo de **APIs deprecated** (AP-15) traz uma tabela por stack (Python, SQLAlchemy, Flask, Node.js, Express, JavaScript, Java) com a chamada antiga e a substituta, e exige que o relatório diga explicitamente quando nada foi encontrado.

### Como garanti que é agnóstica de tecnologia

- As heurísticas de detecção são tabelas de **evidências → conclusão** para 8 linguagens e ~12 frameworks (manifesto, imports, bootstrap), não regras específicas de Flask.
- Os sinais de cada anti-pattern são descritos pelo comportamento ("query dentro de loop sobre o resultado de outra query") e exemplificados em várias sintaxes.
- O playbook alterna exemplos Python e Node, e a instrução é "traduza o padrão, não a sintaxe".
- O layout MVC alvo usa os mesmos nomes de pasta em qualquer stack, e a tabela "Adapting to the project's current state" diz o que fazer em monolito, em camadas nominais e em projeto parcialmente organizado.
- A mesma pasta da skill foi copiada sem alteração para os 3 projetos.

### Desafios e como resolvi

| Desafio | Solução |
|---|---|
| "A aplicação continua funcionando" é vago | Baseline de todos os endpoints antes da refatoração e comparação de status + formato depois. |
| Refatorar sem quebrar clientes, mas corrigindo segurança | Regra de contrato no SKILL.md: só mudanças de segurança/correção, sempre listadas. |
| Projeto 3 já tem pastas — risco de a skill dizer "está ok" | Instrução explícita para auditar a própria divisão em camadas ("ter pastas não é estar limpo") e uma linha específica para projetos parcialmente organizados nas guidelines. |
| Flask em modo debug deixa um processo filho vivo na porta 5000 após parar o servidor (o primeiro teste do projeto 3 bateu no servidor do projeto 1) | A Fase 3 manda matar a **árvore** de processos; a config nova desliga debug por padrão. |
| Transações no Node com uma única conexão SQLite em memória | `Database.transaction()` serializa as transações numa fila de promises para que `BEGIN/COMMIT` de requisições diferentes não se misturem. |
| Hash de senha seguro sem adicionar dependências | `werkzeug.security` (já vem com Flask) e `crypto.scrypt` (nativo do Node). Token assinado com `itsdangerous` (dependência do Flask). |
| Provar que a skill funciona sozinha, sem ajuda manual | Copiei a skill para um clone limpo do repositório base e rodei `/refactor-arch` em sessões novas do Claude Code nos 3 projetos. Esse código e esses relatórios são os que estão neste repositório. |

---

## C) Resultados

### Resumo das auditorias (Fase 2)

| Projeto | CRITICAL | HIGH | MEDIUM | LOW | Total | APIs deprecated |
|---|---|---|---|---|---|---|
| 1 — code-smells-project | 6 | 6 | 5 | 4 | **21** | nenhuma encontrada |
| 2 — ecommerce-api-legacy | 5 | 4 | 6 | 3 | **18** | nenhuma encontrada |
| 3 — task-manager-api | 4 | 6 | 6 | 4 | **20** | `datetime.utcnow()`, `Model.query.get()` |

Todos os problemas da análise manual de cada projeto aparecem nos relatórios gerados pela skill.

### Antes / depois

**Projeto 1 — code-smells-project**

```
ANTES                         DEPOIS
app.py         (88 linhas)    app.py                        # launcher: python app.py
controllers.py (292)          src/
models.py      (314)          ├── app.py                    # composition root (create_app)
database.py    (86)           ├── config/settings.py        # env vars
                              ├── database/connection.py    # connect(), schema, transaction()
                              ├── database/seed.py          # seed com senhas em hash, migração de senhas antigas
                              ├── database/session.py       # uma conexão por request (flask.g)
                              ├── models/                   # errors, produto, usuario, pedido, relatorio, sistema
                              ├── controllers/              # produto, usuario, pedido, relatorio, sistema, admin
                              ├── views/routes.py           # URL → controller
                              ├── middlewares/              # error_handler, auth (Bearer token, require_admin)
                              └── services/                 # password_service, token_service, notification_service
```

**Projeto 2 — ecommerce-api-legacy**

```
ANTES                          DEPOIS
src/app.js        (14)         src/
src/AppManager.js (141)        ├── app.js                    # launcher (npm start)
src/utils.js      (25)         ├── server.js                 # composition root: createApp(settings)
                               ├── config/settings.js
                               ├── database/connection.js    # sqlite promisificado, transaction(), schema, seed
                               ├── errors.js
                               ├── models/                   # user, course, enrollment, payment, auditLog, financialReport
                               ├── services/                 # logger, passwordHasher, paymentGateway, checkoutService
                               ├── controllers/              # checkout, report, user
                               ├── views/routes.js
                               └── middlewares/              # asyncHandler, requireAdmin, errorHandler
```

**Projeto 3 — task-manager-api** (estrutura existente mantida, camadas que faltavam adicionadas)

```
ANTES                          DEPOIS
app.py                         app.py                 # launcher fino (python app.py)
database.py                    app_factory.py         # NOVO: create_app() liga config, db, rotas, erros
seed.py                        database.py
models/  (sem regras)          seed.py
routes/  (rotas gordas)        config/settings.py     # NOVO: único arquivo que lê env vars
services/notification_service  controllers/           # NOVO: task, user, category, report, system, common
utils/helpers.py               middlewares/           # NOVO: error_handler, auth (guards por Bearer token)
                               models/                # task, user, category, report: regras, validação e queries
                               routes/                # finas; category_routes.py e system_routes.py separados
                               services/              # token_service (token assinado); notification_service removido (nunca era usado)
                               utils/                 # errors.py, dates.py (helpers.py removido)
```

### Checklist de validação

| Item | P1 | P2 | P3 |
|---|---|---|---|
| **Fase 1** — Linguagem detectada corretamente | ✅ | ✅ | ✅ |
| Framework detectado corretamente (com versão) | ✅ Flask 3.1.1 | ✅ Express 4.22.1 | ✅ Flask 3.0.0 |
| Domínio descrito corretamente | ✅ E-commerce | ✅ LMS/checkout | ✅ Task Manager |
| Número de arquivos condiz com a realidade | ✅ 4 | ✅ 3 | ✅ 15 |
| **Fase 2** — Relatório segue o template | ✅ | ✅ | ✅ |
| Cada finding tem arquivo e linhas exatos | ✅ | ✅ | ✅ |
| Findings ordenados CRITICAL → LOW | ✅ | ✅ | ✅ |
| Mínimo de 5 findings | ✅ 21 | ✅ 18 | ✅ 20 |
| Detecção de APIs deprecated incluída | ✅ (nenhuma) | ✅ (nenhuma) | ✅ (2 APIs) |
| Pausa e pede confirmação antes da Fase 3 | ✅ | ✅ | ✅ |
| **Fase 3** — Estrutura segue MVC | ✅ | ✅ | ✅ |
| Config extraída (sem hardcoded) | ✅ | ✅ | ✅ |
| Models abstraem os dados | ✅ | ✅ | ✅ |
| Views/Routes separadas | ✅ | ✅ | ✅ |
| Controllers concentram o fluxo | ✅ | ✅ | ✅ |
| Error handling centralizado | ✅ | ✅ | ✅ |
| Entry point claro | ✅ | ✅ | ✅ |
| Aplicação inicia sem erros | ✅ | ✅ | ✅ |
| Endpoints originais respondem | ✅ 19/19 rotas (25/25 chamadas) + 32/32 ataques | ✅ 3/3 endpoints (11 chamadas) | ✅ 22/22 endpoints (25/25 chamadas) + 37/37 ataques |
| CORS restrito por padrão (sem `*`) | ✅ | — (sem CORS) | ✅ |

### Screenshots e logs da validação

Na Fase 3, a skill sobe a aplicação original, grava a resposta de cada endpoint, refatora, sobe de novo e compara. O resultado está no bloco `## Validation` de cada saída:

| Projeto | Resultado da Fase 3 | Saída completa | Screenshots |
|---|---|---|---|
| 1 | App sobe; **25/25** chamadas com o mesmo status do baseline (19/19 rotas), fora as mudanças listadas abaixo; **32/32** ataques bloqueados, incluindo CORS (`http://evil.example` recusado) | `reports/logs/phase3-project-1.md` | `prints/p1-*.png` |
| 2 | App sobe; **3/3** endpoints respondem (11 chamadas) | `reports/logs/phase3-project-2.md` | `prints/p2-*.png` |
| 3 | App sobe; **22/22** endpoints respondem (25/25 chamadas; só diferem pela remoção de `password`); **37/37** ataques de segurança, CORS e correção passam (tomada do admin via `PUT /users/1` sem token → 401) | `reports/logs/phase3-project-3.md` | `prints/p3-*.png` |

Os prints mostram, por projeto, a Fase 1 (`p*-fase1*.png`), o relatório da Fase 2 (`p*-fase2-*.png`) e o resumo da Fase 3 com a validação (`p*-fase3*.png`).

### Mudanças de contrato intencionais (todas por segurança ou correção)

| Projeto | Mudança |
|---|---|
| P1 | `GET /usuarios` e `/usuarios/<id>` não devolvem mais `senha`; `/health` não devolve `secret_key`, `db_path`, `debug`. |
| P1 | `POST /login` ganha a chave `token`; login com SQL injection agora responde 401. |
| P1 | `/admin/*` exige `Authorization: Bearer <token de admin>` (401 sem token ou token inválido, 403 para não-admin); `/admin/query` aceita só um `SELECT`, numa conexão somente leitura (400 para o resto). |
| P1 | Erros sempre trazem `"sucesso": false`; URL desconhecida responde 404 em JSON; entrada inválida responde 400 (antes 500 ou aceita); status de pedido inexistente responde 404 (antes 200); email duplicado responde 409. |
| P1 | `DELETE /produtos/<id>` vira exclusão lógica: o produto some das leituras, e os pedidos antigos mantêm o nome. |
| P1, P3 | O host padrão passa a ser `127.0.0.1` com debug desligado (`HOST=0.0.0.0` para expor). A porta continua 5000. |
| P1, P3 | CORS deixa de aceitar qualquer origem: o padrão é `http://localhost:3000,http://127.0.0.1:3000` (nunca `*`, nem no código nem no `.env.example`). Outro ambiente define a própria lista em `CORS_ORIGINS`. |
| P2 | `GET /api/admin/financial-report` e `DELETE /api/users/:id` exigem o header `X-Admin-Token` (401 sem ele); ficam bloqueados se `ADMIN_TOKEN` não estiver definido. |
| P2 | `DELETE` de usuário inexistente responde 404 (antes 200); o `DELETE` remove também matrículas e pagamentos. |
| P2 | Novo usuário sem `pwd` responde 400 (antes ganhava a senha `123456`); cartão, email, `c_id` ou JSON inválidos respondem 400; pagamento recusado não cria mais o usuário. |
| P3 | `password` sai de todas as respostas de usuário; `/login` devolve um token assinado de verdade (antes `fake-jwt-token-<id>`). |
| P3 | Definir `role` diferente de `user` em `POST /users` exige um bearer token de admin (401 sem token, 403 se não for admin). |
| P3 | `PUT /users/<id>` e `DELETE /users/<id>` exigem bearer token na rota inteira (401 sem token); só o dono da conta ou um admin passa (403), e só admin muda `role`/`active`. Antes, sem token, dava para trocar email e senha do admin e entrar como ele. |
| P3 | Entrada inválida responde 400 em JSON (antes 500 ou página HTML); rota desconhecida/405 responde JSON; `DELETE /categories/<id>` zera o `category_id` das tasks. Bancos antigos usam MD5, então é preciso rodar `python seed.py` de novo. |

### Observações sobre stacks diferentes

- **Python/Flask monolítico (P1):** a maior transformação. Os 4 arquivos viraram cerca de 30 módulos em `src/`, e a conexão global virou uma conexão por requisição sem mudar as respostas.
- **Node/Express (P2):** o trabalho principal foi trocar o callback hell por `async/await` e pôr o checkout numa única transação. A skill também separou um `checkoutService` com as regras de pagamento.
- **Python/Flask parcialmente organizado (P3):** a skill **não** recriou tudo em `src/`. Ela manteve `models/`, `routes/`, `services/` e `utils/` e adicionou só o que faltava (`controllers/`, `config/`, `middlewares/`, `app_factory.py`). Mesmo "organizado", o projeto teve 20 findings, 4 deles CRITICAL.
- **Correção após revisão (P3):** na primeira versão, a skill protegeu só o campo `role` do `PUT /users/<id>`. Sem token, ainda dava para trocar email e senha do admin do seed e entrar como ele. A skill foi reforçada (catálogo AP-05, playbook PB-05b e Fase 3 do `SKILL.md`): autorização é por rota inteira, nunca por campo, e a Fase 3 agora **ataca** cada correção de segurança (sem token, token de outro usuário, auto-promoção de role). A skill foi rodada de novo no código original do P3; a tomada do admin via `PUT /users/1` agora responde 401.
- **Correção após revisão (P1, P3 — CORS):** o AP-11 recomendava ler o CORS do ambiente com padrão seguro, mas os dois `settings.py` ainda usavam `*` como padrão de `CORS_ORIGINS`. O PB-01 do playbook agora exige uma lista restrita de origens como padrão (nunca `*`, nem no `.env.example`). O catálogo (AP-11) passou a tratar `*` como padrão como CORS aberto, e a Fase 3 do `SKILL.md` ganhou um teste de CORS. A skill foi rodada de novo no código original do P1 e do P3: `Origin: http://evil.example` não recebe `Access-Control-Allow-Origin`, e `http://localhost:3000` recebe a própria origem de volta (não `*`).
- **Pontos deixados em aberto de propósito** (listados na saída da Fase 3): no P1, as rotas de escrita de produtos e pedidos continuam públicas, e as senhas de demonstração dos clientes do seed continuam conhecidas (guardadas em hash). Mudar isso quebraria o contrato original.

---

## D) Como Executar

### Pré-requisitos

- [Claude Code](https://docs.anthropic.com/en/docs/claude-code/overview) instalado e autenticado (`claude --version`).
- Python 3.10+ (testado com 3.12) e Node.js 18+ (testado com 24).

### Rodar a skill

A skill já está em `.claude/skills/refactor-arch/` dentro de cada projeto. O código atual já está refatorado, então para auditar o código **original** use um clone limpo do repositório base e copie a pasta da skill para dentro de cada projeto:

```bash
git clone https://github.com/devfullcycle/mba-ia-refactor-projects-skill original
cp -r code-smells-project/.claude original/code-smells-project/
cp -r ecommerce-api-legacy/.claude original/ecommerce-api-legacy/
cp -r task-manager-api/.claude original/task-manager-api/
cd original
```

```bash
# Projeto 1
cd code-smells-project
claude "/refactor-arch"

# Projeto 2
cd ../ecommerce-api-legacy
claude "/refactor-arch"

# Projeto 3
cd ../task-manager-api
claude "/refactor-arch"
```

A skill imprime a Fase 1, depois o relatório da Fase 2, e **para** com `Proceed with refactoring (Phase 3)? [y/n]`. Responda `y` para refatorar.

### Validar que a refatoração funcionou

```bash
# Projeto 1 — http://localhost:5000
cd code-smells-project
pip install -r requirements.txt
rm -f loja.db                                    # o admin do seed é criado no primeiro boot
SEED_ADMIN_PASSWORD=admin123 python app.py
curl localhost:5000/health
curl localhost:5000/produtos
curl -X POST localhost:5000/login -H "Content-Type: application/json" -d '{"email":"joao@email.com","senha":"123456"}'
curl -X POST localhost:5000/login -H "Content-Type: application/json" -d '{"email":"admin@loja.com","senha":"admin123"}'   # copie o "token"
curl -X POST localhost:5000/admin/reset-db                                        # 401
curl -X POST localhost:5000/admin/reset-db -H "Authorization: Bearer <token>"     # 200
curl -si localhost:5000/health -H "Origin: http://evil.example" | grep -i access-control   # nada (CORS recusa)
curl -si localhost:5000/health -H "Origin: http://localhost:3000" | grep -i access-control # http://localhost:3000

# Projeto 2 — http://localhost:3000
cd ../ecommerce-api-legacy
npm install
ADMIN_TOKEN=test123 npm start
# use as requisições de api.http (ponha o mesmo token em @adminToken)

# Projeto 3 — http://localhost:5000
cd ../task-manager-api
pip install -r requirements.txt
python seed.py
python app.py
curl localhost:5000/tasks
curl localhost:5000/reports/summary
curl -X POST localhost:5000/login -H "Content-Type: application/json" -d '{"email":"joao@email.com","password":"1234"}'
```

Para cada projeto: a aplicação deve subir sem traceback e os endpoints devem responder como descrito na seção C.

---
