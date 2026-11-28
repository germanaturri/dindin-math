import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app          # noqa: E402
from app import seguranca           # noqa: E402
from app.db import criar_banco      # noqa: E402


@pytest.fixture()
def app(tmp_path):
    app = create_app({"DATABASE": str(tmp_path / "teste.db"), "TESTING": True, "SECRET_KEY": "teste"})
    with app.app_context():
        criar_banco(com_dados_exemplo=True)
    seguranca._tentativas.clear()
    yield app


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def logado(client):
    """Cliente autenticado com a usuária de demonstração (dados do 02_dml.sql)."""
    r = client.post("/api/auth/login", json={"email": "demo@dindin.com", "senha": "Demo1234"})
    assert r.status_code == 200
    return client


def novo_usuario(client, email="outra@exemplo.com"):
    r = client.post("/api/auth/registrar", json={"nome": "Outra Pessoa", "email": email, "senha": "Senha1234"})
    assert r.status_code == 201
    return r.json["usuario"]
