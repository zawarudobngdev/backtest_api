import os
import sys


def find_project_root(start_dir: str) -> str:
    cur = os.path.abspath(start_dir)
    while True:
        # considera raiz validada se existir pasta 'app' com __init__.py
        if os.path.isdir(os.path.join(cur, "app")) and os.path.isfile(os.path.join(cur, "app", "__init__.py")):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            # não achou: retorna o diretório pai do diretório dos testes como fallback
            return os.path.abspath(os.path.join(start_dir, ".."))
        cur = parent


ROOT = find_project_root(os.path.dirname(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# agora imports dos fixtures (após garantir sys.path)
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.db.base import Base
from app.main import app
from app.db import models as dbmodels


@pytest.fixture(scope='session')
def engine(tmp_path_factory):
    db_file = tmp_path_factory.mktemp('data') / 'test.db'
    url = f"sqlite:///{db_file}"
    engine = create_engine(url, connect_args={'check_same_thread': False})
    Base.metadata.create_all(bind=engine)
    return engine


@pytest.fixture()
def db_session(engine):
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()

    # Usar merge evita IntegrityError se já existir
    sym = dbmodels.Symbol(ticker='TEST', name='Test Symbol')
    session.merge(sym)
    session.commit()

    yield session

    # Limpa para o próximo teste
    session.query(dbmodels.Symbol).filter_by(ticker='TEST').delete()
    session.commit()
    session.close()


@pytest.fixture()
def client(db_session, monkeypatch):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    from app.db.session import get_db as original_get_db
    app.dependency_overrides[original_get_db] = override_get_db
    client = TestClient(app)
    yield client
    app.dependency_overrides.pop(original_get_db, None)
