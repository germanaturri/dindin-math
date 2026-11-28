"""Relatórios e simulador."""
import pytest

from app.api.simulador import parcela_price, taxa_implicita


def test_resumo_bate_com_o_extrato(logado):
    r = logado.get("/api/relatorios/resumo?mes=2026-11").json
    t = logado.get("/api/lancamentos?mes=2026-11").json["totais"]
    assert (r["entradas"], r["saidas"], r["saldo"]) == (t["entradas"], t["saidas"], t["saldo"])


def test_percentuais_por_categoria_somam_100(logado):
    itens = logado.get("/api/relatorios/por-categoria?mes=2026-11").json["itens"]
    assert abs(sum(i["percentual"] for i in itens) - 100) < 0.5


def test_evolucao_tem_n_meses(logado):
    dados = logado.get("/api/relatorios/evolucao?ate=2026-11&meses=6").json
    assert [d["mes"] for d in dados] == ["2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11"]


def test_mes_invalido(logado):
    assert logado.get("/api/relatorios/resumo?mes=2026-13").status_code == 422


def test_demonstrativo_csv(logado):
    r = logado.get("/api/relatorios/demonstrativo.csv?mes=2026-11")
    texto = r.data.decode("utf-8-sig")
    assert r.status_code == 200 and "text/csv" in r.content_type
    assert "Saldo do mês" in texto and "Salário" in texto


def test_tabela_price_valor_conhecido():
    # R$ 1.000 em 12x a 1% a.m. -> parcela de R$ 88,85 (valor de referência da matemática financeira)
    assert round(parcela_price(1000, 0.01, 12), 2) == 88.85
    assert parcela_price(1200, 0, 12) == 100


def test_taxa_implicita_recupera_a_taxa():
    pmt = parcela_price(1000, 0.03, 10)
    assert taxa_implicita(1000, pmt, 10) == pytest.approx(0.03, abs=1e-6)


def test_simulador_api(logado):
    r = logado.post("/api/simulador/parcelamento", json={"valor": "1000", "parcelas": 12, "juros_mensal": "1", "valor_a_vista": "950"})
    j = r.json
    assert r.status_code == 200 and j["valor_parcela"] == 88.85 and len(j["tabela"]) == 12
    assert j["tabela"][-1]["saldo"] == 0
    assert j["comparacao_a_vista"]["diferenca"] > 0
