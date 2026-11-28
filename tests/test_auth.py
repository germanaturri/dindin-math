"""Autenticação e segurança."""
from conftest import novo_usuario


def test_rota_protegida_sem_login_retorna_401(client):
    assert client.get("/api/lancamentos").status_code == 401


def test_cadastro_cria_categorias_padrao_e_loga(client):
    novo_usuario(client)
    r = client.get("/api/categorias")
    assert r.status_code == 200 and len(r.json) == 11


def test_senha_guardada_como_hash(app, client):
    novo_usuario(client, "hash@exemplo.com")
    from app.db import conectar
    linha = conectar(app.config["DATABASE"]).execute(
        "SELECT senha_hash FROM usuario WHERE email = 'hash@exemplo.com'").fetchone()
    assert "Senha1234" not in linha["senha_hash"] and linha["senha_hash"].startswith(("scrypt:", "pbkdf2:"))


def test_cadastro_valida_campos(client):
    r = client.post("/api/auth/registrar", json={"nome": "A", "email": "invalido", "senha": "123"})
    assert r.status_code == 422
    assert set(r.json["campos"]) == {"nome", "email", "senha"}


def test_email_duplicado(client):
    r = client.post("/api/auth/registrar", json={"nome": "Demo", "email": "DEMO@dindin.com", "senha": "Senha1234"})
    assert r.status_code == 409


def test_login_errado_e_limite_de_tentativas(client):
    for _ in range(5):
        assert client.post("/api/auth/login", json={"email": "demo@dindin.com", "senha": "x"}).status_code == 401
    r = client.post("/api/auth/login", json={"email": "demo@dindin.com", "senha": "Demo1234"})
    assert r.status_code == 429


def test_logout_encerra_sessao(logado):
    assert logado.post("/api/auth/logout", json={}).status_code == 200
    assert logado.get("/api/auth/me").status_code == 401


def test_cabecalhos_de_seguranca(client):
    r = client.get("/api/saude")
    assert r.headers["X-Frame-Options"] == "DENY"
    assert "default-src 'self'" in r.headers["Content-Security-Policy"]


def test_exige_json_nas_alteracoes(logado):
    r = logado.post("/api/categorias", data="nome=x", content_type="application/x-www-form-urlencoded")
    assert r.status_code == 415
