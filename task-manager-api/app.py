from app_factory import create_app
from database import db  # noqa: F401  re-exported for seed.py

app = create_app()

if __name__ == '__main__':
    app.run(host=app.config['HOST'], port=app.config['PORT'], debug=app.config['DEBUG'])
