"""Recuperação de senha (esqueci minha senha)."""
import datetime as dt

from app.db import conectar


def pedir_link(client, email="demo@dindin.com"):
    r = client.post("/api/auth/esqueci-senha", json={"email": email})
    assert r.status_code == 200
    return r.json


def token_de(resposta):
    return resposta["link_demonstracao"].split("token=")[1]


def test_fluxo_completo(client):
    token = token_de(pedir_link(client))
    assert client.get(f"/api/auth/redefinir-senha/validar?token={token}").json["email"] == "de***@dindin.com"
    r = client.post("/api/auth/redefinir-senha", json={"token": token, "senha": "NovaSenha9"})
    assert r.status_code == 200
    assert client.post("/api/auth/login", json={"email": "demo@dindin.com", "senha": "Demo1234"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "demo@dindin.com", "senha": "NovaSenha9"}).status_code == 200


def test_resposta_igual_para_email_inexistente(client):
    existe, nao_existe = pedir_link(client), pedir_link(client, "ninguem@exemplo.com")
    assert existe["mensagem"] == nao_existe["mensagem"]
    assert "link_demonstracao" not in nao_existe


def test_token_guardado_somente_como_hash(app, client):
    token = token_de(pedir_link(client))
    linhas = conectar(app.config["DATABASE"]).execute("SELECT token_hash FROM recuperacao_senha").fetchall()
    assert len(linhas) == 1 and linhas[0]["token_hash"] != token and len(linhas[0]["token_hash"]) == 64


def test_token_so_pode_ser_usado_uma_vez(client):
    token = token_de(pedir_link(client))
    assert client.post("/api/auth/redefinir-senha", json={"token": token, "senha": "NovaSenha9"}).status_code == 200
    assert client.post("/api/auth/redefinir-senha", json={"token": token, "senha": "OutraSenha9"}).status_code == 400


def test_novo_pedido_invalida_o_anterior(client):
    antigo = token_de(pedir_link(client))
    novo = token_de(pedir_link(client))
    assert client.get(f"/api/auth/redefinir-senha/validar?token={antigo}").status_code == 400
    assert client.get(f"/api/auth/redefinir-senha/validar?token={novo}").status_code == 200


def test_token_expirado(app, client):
    token = token_de(pedir_link(client))
    con = conectar(app.config["DATABASE"])
    passado = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=1)).strftime("%Y-%m-%d %H:%M:%S")
    con.execute("UPDATE recuperacao_senha SET criado_em = '2000-01-01 00:00:00', expira_em = ?", (passado,))
    con.commit()
    assert client.post("/api/auth/redefinir-senha", json={"token": token, "senha": "NovaSenha9"}).status_code == 400


def test_token_invalido(client):
    assert client.get("/api/auth/redefinir-senha/validar?token=abc").status_code == 400
    assert client.post("/api/auth/redefinir-senha", json={"token": "x" * 43, "senha": "NovaSenha9"}).status_code == 400


def test_nova_senha_fraca_e_recusada(client):
    token = token_de(pedir_link(client))
    r = client.post("/api/auth/redefinir-senha", json={"token": token, "senha": "12345678"})
    assert r.status_code == 422 and "senha" in r.json["campos"]


def test_redefinir_encerra_sessoes_antigas(app):
    logado, outro = app.test_client(), app.test_client()
    assert logado.post("/api/auth/login", json={"email": "demo@dindin.com", "senha": "Demo1234"}).status_code == 200
    token = token_de(pedir_link(outro))
    outro.post("/api/auth/redefinir-senha", json={"token": token, "senha": "NovaSenha9"})
    assert logado.get("/api/auth/me").status_code == 401


def test_limite_de_pedidos(client):
    for _ in range(3):
        pedir_link(client)
    assert client.post("/api/auth/esqueci-senha", json={"email": "demo@dindin.com"}).status_code == 429


def test_redefinir_libera_login_bloqueado(client):
    for _ in range(5):
        client.post("/api/auth/login", json={"email": "demo@dindin.com", "senha": "errada"})
    token = token_de(pedir_link(client))
    client.post("/api/auth/redefinir-senha", json={"token": token, "senha": "NovaSenha9"})
    assert client.post("/api/auth/login", json={"email": "demo@dindin.com", "senha": "NovaSenha9"}).status_code == 200


def test_em_producao_link_nao_aparece_e_falha_de_email_nao_derruba(client, monkeypatch):
    # servidor público: modo demonstração desligado e SMTP inacessível
    monkeypatch.setenv("DINDIN_MODO_DEMO", "0")
    monkeypatch.setenv("DINDIN_SMTP_HOST", "127.0.0.1")
    monkeypatch.setenv("DINDIN_SMTP_PORTA", "1")
    r = client.post("/api/auth/esqueci-senha", json={"email": "demo@dindin.com"})
    assert r.status_code == 200 and "link_demonstracao" not in r.json
