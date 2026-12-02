"""Script para popular o banco com dados iniciais"""
from datetime import timedelta

from application import create_app
from database import db, transaction
from models.category import Category
from models.task import Task
from models.user import User
from utils.dates import utcnow

USERS = [
    ('João Silva', 'joao@email.com', '1234', 'admin'),
    ('Maria Santos', 'maria@email.com', 'abcd', 'user'),
    ('Pedro Oliveira', 'pedro@email.com', 'pass', 'manager'),
]

CATEGORIES = [
    ('Backend', 'Tarefas de backend', '#3498db'),
    ('Frontend', 'Tarefas de frontend', '#2ecc71'),
    ('DevOps', 'Tarefas de infraestrutura', '#e74c3c'),
    ('Bug', 'Correção de bugs', '#e67e22'),
]


def seed_data():
    app = create_app()
    with app.app_context(), transaction() as session:
        session.execute(db.delete(Task))
        session.execute(db.delete(User))
        session.execute(db.delete(Category))

        joao, maria, pedro = users = [User(name=n, email=e, role=r) for n, e, _, r in USERS]
        for user, (_, _, password, _) in zip(users, USERS):
            user.set_password(password)
        backend, frontend, devops, bug = categories = [
            Category(name=n, description=d, color=c) for n, d, c in CATEGORIES
        ]
        session.add_all(users + categories)
        session.flush()

        now = utcnow()
        tasks = [
            Task(title='Implementar autenticação JWT', description='Adicionar autenticação real com JWT', status='pending', priority=1, user_id=joao.id, category_id=backend.id, due_date=now - timedelta(days=3)),
            Task(title='Criar tela de login', description='Tela de login responsiva', status='in_progress', priority=2, user_id=maria.id, category_id=frontend.id, due_date=now + timedelta(days=5)),
            Task(title='Configurar CI/CD', description='Pipeline com GitHub Actions', status='done', priority=2, user_id=pedro.id, category_id=devops.id, tags='devops,ci,github'),
            Task(title='Corrigir bug no filtro de busca', description='Filtro não funciona com caracteres especiais', status='pending', priority=1, user_id=joao.id, category_id=bug.id, due_date=now - timedelta(days=1)),
            Task(title='Adicionar paginação na API', description='Endpoints retornam todos os registros', status='pending', priority=3, user_id=joao.id, category_id=backend.id, due_date=now + timedelta(days=10)),
            Task(title='Escrever testes unitários', description='Cobertura mínima de 80%', status='pending', priority=2, user_id=maria.id, category_id=backend.id),
            Task(title='Documentar API com Swagger', description='Gerar documentação automática', status='cancelled', priority=4, user_id=pedro.id, category_id=backend.id),
            Task(title='Refatorar models', description='Melhorar organização dos models', status='in_progress', priority=3, user_id=maria.id, category_id=backend.id, tags='refactor,tech-debt'),
            Task(title='Configurar monitoramento', description='Prometheus + Grafana', status='pending', priority=4, user_id=pedro.id, category_id=devops.id, due_date=now + timedelta(days=20)),
            Task(title='Melhorar validações de input', description='Usar marshmallow ou pydantic', status='pending', priority=3, user_id=joao.id, category_id=backend.id, tags='improvement,validation'),
        ]
        session.add_all(tasks)

    with app.app_context():
        print('Seed concluído com sucesso!')
        print(f'  {User.count()} usuários')
        print(f'  {Category.count()} categorias')
        print(f'  {Task.count()} tasks')


if __name__ == '__main__':
    seed_data()
