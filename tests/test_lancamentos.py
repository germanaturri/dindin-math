"""Lançamentos, cartões e faturas pela API."""
from conftest import novo_usuario

COMPRA = {"tipo": "SAIDA", "descricao": "Fone", "valor": "100,00", "data": "2026-11-12",
          "categoria_id": 10, "forma_pagamento_id": 4, "cartao_id": 1}


def test_extrato_do_mes_com_totais(logado):
    r = logado.get("/api/lancamentos?mes=2026-11")
    t = r.json["totais"]
    assert r.status_code == 200 and t["entradas"] == 3200.0
    assert round(t["entradas"] - t["saidas"], 2) == t["saldo"]


def test_registrar_entrada_no_pix(logado):
    r = logado.post("/api/lancamentos", json={"tipo": "ENTRADA", "descricao": "Bico", "valor": "1.234,56",
                                              "data": "2026-11-12", "categoria_id": 2, "forma_pagamento_id": 2})
    assert r.status_code == 201
    l = r.json["lancamentos"][0]
    assert l["valor_centavos"] == 123456 and l["fatura_id"] is None


def test_validacao_devolve_todos_os_erros(logado):
    r = logado.post("/api/lancamentos", json={"tipo": "X", "valor": "-3", "data": "2026-13-40"})
    assert r.status_code == 422
    assert {"tipo", "valor", "data", "descricao", "categoria_id", "forma_pagamento_id"} <= set(r.json["campos"])


def test_categoria_deve_corresponder_ao_tipo(logado):
    r = logado.post("/api/lancamentos", json={**COMPRA, "categoria_id": 1})   # 1 = Salário (entrada)
    assert r.status_code == 422 and "categoria_id" in r.json["campos"]


def test_entrada_nao_pode_ser_no_credito(logado):
    r = logado.post("/api/lancamentos", json={**COMPRA, "tipo": "ENTRADA", "categoria_id": 1})
    assert r.status_code == 422


def test_compra_no_credito_cai_na_fatura_certa(logado):
    r = logado.post("/api/lancamentos", json=COMPRA)       # Nubank fecha dia 3
    assert r.json["lancamentos"][0]["fatura_mes"] == "2026-12"


def test_compra_parcelada(logado):
    r = logado.post("/api/lancamentos", json={**COMPRA, "parcelas": 3})
    assert r.status_code == 201
    ls = r.json["lancamentos"]
    assert [l["valor_centavos"] for l in ls] == [3334, 3333, 3333]
    assert [l["fatura_mes"] for l in ls] == ["2026-12", "2027-01", "2027-02"]
    assert [l["data"] for l in ls] == ["2026-11-12", "2026-12-12", "2027-01-12"]
    assert len({l["grupo_parcelamento"] for l in ls}) == 1


def test_parcelamento_so_no_credito(logado):
    r = logado.post("/api/lancamentos", json={**COMPRA, "forma_pagamento_id": 3, "parcelas": 2})
    assert r.status_code == 422 and "parcelas" in r.json["campos"]


def test_editar_parcela_so_campos_permitidos(logado):
    ls = logado.post("/api/lancamentos", json={**COMPRA, "parcelas": 2}).json["lancamentos"]
    assert logado.put(f"/api/lancamentos/{ls[0]['id']}", json={"valor": "60"}).status_code == 409
    r = logado.put(f"/api/lancamentos/{ls[0]['id']}", json={"descricao": "Fone bluetooth (1/2)"})
    assert r.status_code == 200 and r.json["descricao"] == "Fone bluetooth (1/2)"


def test_excluir_todas_as_parcelas(logado):
    ls = logado.post("/api/lancamentos", json={**COMPRA, "parcelas": 4}).json["lancamentos"]
    r = logado.delete(f"/api/lancamentos/{ls[1]['id']}?grupo=1")
    assert r.status_code == 200 and "4 parcelas" in r.json["mensagem"]
    assert logado.get(f"/api/lancamentos/{ls[0]['id']}").status_code == 404


def test_usuario_nao_ve_dados_de_outro(client):
    novo_usuario(client)
    assert client.get("/api/lancamentos/1").status_code == 404
    assert client.get("/api/cartoes/1").status_code == 404
    assert client.get("/api/lancamentos?mes=todos").json["totais"]["quantidade"] == 0


def test_categoria_em_uso_nao_pode_ser_excluida(logado):
    assert logado.delete("/api/categorias/4").status_code == 409


def test_fatura_total_e_pagamento(logado):
    logado.post("/api/lancamentos", json=COMPRA)
    faturas = logado.get("/api/cartoes/1/faturas").json
    dez = next(f for f in faturas if f["mes_referencia"] == "2026-12")
    detalhe = logado.get(f"/api/faturas/{dez['id']}").json
    assert round(sum(l["valor"] for l in detalhe["lancamentos"]), 2) == detalhe["total"]
    r = logado.post(f"/api/faturas/{dez['id']}/pagar", json={"data_pagamento": "2026-12-08"})
    assert r.json["fatura"]["status"] == "PAGA"
    assert logado.post(f"/api/faturas/{dez['id']}/pagar", json={}).status_code == 409
    assert logado.post(f"/api/faturas/{dez['id']}/reabrir", json={}).json["fatura"]["status"] != "PAGA"


def test_limite_usado_do_cartao(logado):
    antes = logado.get("/api/cartoes/1").json["usado"]
    logado.post("/api/lancamentos", json=COMPRA)
    assert round(logado.get("/api/cartoes/1").json["usado"] - antes, 2) == 100.0
