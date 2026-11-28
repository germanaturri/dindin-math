"""Testes unitários das regras de negócio do cartão (sem banco)."""
import datetime as dt

import pytest

from app.servicos.faturas import calcular_datas_fatura, dividir_parcelas, somar_meses_data, status_calculado

D = dt.date


@pytest.mark.parametrize("compra, fech, venc, esperado", [
    (D(2026, 11, 2), 3, 10, ("2026-11", "2026-11-03", "2026-11-10")),   # antes do fechamento
    (D(2026, 11, 3), 3, 10, ("2026-12", "2026-12-03", "2026-12-10")),   # no dia do fechamento -> próxima
    (D(2026, 11, 20), 25, 5, ("2026-12", "2026-11-25", "2026-12-05")),  # vencimento no mês seguinte
    (D(2026, 12, 28), 25, 5, ("2027-02", "2027-01-25", "2027-02-05")),  # virada de ano
])
def test_datas_da_fatura(compra, fech, venc, esperado):
    d = calcular_datas_fatura(compra, fech, venc)
    assert (d["mes_referencia"], d["data_fechamento"], d["data_vencimento"]) == esperado


def test_parcelas_caem_em_faturas_consecutivas():
    meses = [calcular_datas_fatura(D(2026, 11, 12), 3, 10, p)["mes_referencia"] for p in (1, 2, 3)]
    assert meses == ["2026-12", "2027-01", "2027-02"]


@pytest.mark.parametrize("valor, n", [(10000, 3), (1, 1), (999, 7), (240000, 6), (38990, 3)])
def test_divisao_de_parcelas_soma_exatamente_o_total(valor, n):
    partes = dividir_parcelas(valor, n)
    assert len(partes) == n and sum(partes) == valor
    assert max(partes) - min(partes) < n          # diferença só pelos centavos de resto


def test_resto_fica_na_primeira_parcela():
    assert dividir_parcelas(10000, 3) == [3334, 3333, 3333]


def test_somar_meses_respeita_fim_do_mes():
    assert somar_meses_data(D(2026, 1, 31), 1) == D(2026, 2, 28)
    assert somar_meses_data(D(2026, 11, 12), 3) == D(2027, 2, 12)


def test_status_calculado():
    f = {"status": "ABERTA", "data_fechamento": "2026-11-03"}
    assert status_calculado(f, D(2026, 11, 2)) == "ABERTA"
    assert status_calculado(f, D(2026, 11, 3)) == "FECHADA"
    assert status_calculado({**f, "status": "PAGA"}, D(2026, 11, 5)) == "PAGA"
