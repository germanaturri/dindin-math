"""Simulador de compra parcelada (UC14) - a parte "Math" do DinDin Math.

Tabela Price (sistema francês de amortização): parcelas iguais.
    PMT = PV * i / (1 - (1 + i) ** -n)
Quando o usuário informa também o preço à vista, descobrimos a taxa de juros
embutida no parcelamento resolvendo a mesma equação para i pelo método da
bisseção (busca numérica), já que não há fórmula fechada para i.
"""
from flask import Blueprint, jsonify

from ..auth import login_obrigatorio
from ..validacao import centavos_para_reais, corpo_json, dinheiro_em_centavos, inteiro, verificar

bp = Blueprint("simulador", __name__, url_prefix="/api/simulador")


def parcela_price(pv: float, i: float, n: int) -> float:
    if i == 0:
        return pv / n
    return pv * i / (1 - (1 + i) ** -n)


def taxa_implicita(pv: float, pmt: float, n: int) -> float | None:
    """Taxa mensal i tal que parcela_price(pv, i, n) == pmt (bisseção)."""
    if pmt * n <= pv:
        return 0.0
    baixo, alto = 0.0, 1.0
    for _ in range(200):
        meio = (baixo + alto) / 2
        if parcela_price(pv, meio, n) > pmt:
            alto = meio
        else:
            baixo = meio
    return (baixo + alto) / 2


@bp.post("/parcelamento")
@login_obrigatorio
def parcelamento():
    dados = corpo_json()
    erros = {}
    valor = dinheiro_em_centavos(dados, "valor", erros)
    n = inteiro(dados, "parcelas", erros, 1, 120)
    try:
        juros = float(str(dados.get("juros_mensal", 0) or 0).replace(",", "."))
        if not 0 <= juros <= 30:
            raise ValueError
    except ValueError:
        erros["juros_mensal"] = "Informe uma taxa entre 0 e 30 (% ao mês)"
        juros = None
    a_vista = dinheiro_em_centavos(dados, "valor_a_vista", erros, obrigatorio=False)
    verificar(erros)

    i = juros / 100
    pv = valor / 100
    pmt = parcela_price(pv, i, n)
    total = pmt * n
    saldo, tabela = pv, []
    for k in range(1, n + 1):
        juros_k = saldo * i
        amort = pmt - juros_k
        saldo = max(saldo - amort, 0)
        tabela.append({"parcela": k, "valor": round(pmt, 2), "juros": round(juros_k, 2),
                       "amortizacao": round(amort, 2), "saldo": round(saldo, 2)})
    resposta = {
        "valor_financiado": centavos_para_reais(valor), "parcelas": n, "juros_mensal": juros,
        "valor_parcela": round(pmt, 2), "total_pago": round(total, 2), "total_juros": round(total - pv, 2),
        "juros_anual_equivalente": round(((1 + i) ** 12 - 1) * 100, 2),
        "tabela": tabela,
    }
    if a_vista:
        av = a_vista / 100
        taxa = taxa_implicita(av, pmt, n)
        resposta["comparacao_a_vista"] = {
            "valor_a_vista": round(av, 2),
            "diferenca": round(total - av, 2),
            "taxa_embutida_mensal": round(taxa * 100, 2) if taxa is not None else None,
            "recomendacao": ("À vista é mais vantajoso" if total - av > 0.005
                             else "Parcelar não custa mais que pagar à vista"),
        }
    return jsonify(resposta)
