import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import modules  # noqa: F401
from app.database import Base, get_db
from app.main import app

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture
def client():
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def categoria_id(client):
    resposta = client.post("/categorias/", json={"nome": "Bebidas"})
    return resposta.json()["id"]


@pytest.fixture
def fornecedor_id(client):
    resposta = client.post(
        "/fornecedores/",
        json={"nome": "Distribuidora Alfa", "cnpj": "12345678000190"},
    )
    return resposta.json()["id"]


@pytest.fixture
def cliente_id(client):
    resposta = client.post(
        "/clientes/", json={"nome": "Daniel Bueno", "cpf_cnpj": "12345678909"}
    )
    return resposta.json()["id"]