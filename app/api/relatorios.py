"""Relatórios e gráficos (UC12 - Dashboard, UC13 - Demonstrativo CSV)."""
import csv
import datetime as dt
import io

from flask import Blueprint, Response, g, jsonify, request

from ..auth import login_obrigatorio
from ..db import get_db
from ..erros import ErroValidacao
from ..servicos.faturas import somar_meses
from ..validacao import centavos_para_reais, mes_param

bp = Blueprint("relatorios", __name__, url_prefix="/api/relatorios")


def _totais(mes: str) -> dict:
    linha = get_db().execute(
        """SELECT COALESCE(SUM(CASE WHEN tipo='ENTRADA' THEN valor_centavos END), 0) AS entradas,
                  COALESCE(SUM(CASE WHEN tipo='SAIDA' THEN valor_centavos END), 0) AS saidas,
                  COALESCE(SUM(CASE WHEN tipo='SAIDA' AND cartao_id IS NOT NULL THEN valor_centavos END), 0) AS credito,
                  COUNT(*) AS qtd
             FROM lancamento WHERE usuario_id = ? AND substr(data, 1, 7) = ?""",
        (g.usuario["id"], mes)).fetchone()
    return dict(linha)


def _variacao(atual: int, anterior: int):
    if anterior == 0:
        return None
    return round((atual - anterior) / anterior * 100, 1)


@bp.get("/resumo")
@login_obrigatorio
def resumo():
    mes = mes_param(request.args.get("mes"))
    a, m = map(int, mes.split("-"))
    mes_ant = "%04d-%02d" % somar_meses(a, m, -1)
    t, ant = _totais(mes), _totais(mes_ant)
    saldo = t["entradas"] - t["saidas"]
    proximas = get_db().execute(
        """SELECT v.fatura_id AS id, c.nome AS cartao, v.mes_referencia, v.data_vencimento, v.total_centavos
             FROM vw_fatura_total v JOIN cartao c ON c.id = v.cartao_id
            WHERE v.usuario_id = ? AND v.status <> 'PAGA' AND v.total_centavos > 0
            ORDER BY v.data_vencimento LIMIT 3""", (g.usuario["id"],)).fetchall()
    return jsonify({
        "mes": mes,
        "entradas": centavos_para_reais(t["entradas"]),
        "saidas": centavos_para_reais(t["saidas"]),
        "saldo": centavos_para_reais(saldo),
        "saidas_no_credito": centavos_para_reais(t["credito"]),
        "taxa_poupanca": round(saldo / t["entradas"] * 100, 1) if t["entradas"] else None,
        "quantidade": t["qtd"],
        "comparativo_mes_anterior": {
            "mes": mes_ant,
            "entradas_pct": _variacao(t["entradas"], ant["entradas"]),
            "saidas_pct": _variacao(t["saidas"], ant["saidas"]),
        },
        "proximas_faturas": [{**dict(f), "total": centavos_para_reais(f["total_centavos"])} for f in proximas],
    })


@bp.get("/por-categoria")
@login_obrigatorio
def por_categoria():
    mes = mes_param(request.args.get("mes"))
    tipo = (request.args.get("tipo") or "SAIDA").upper()
    if tipo not in ("ENTRADA", "SAIDA"):
        raise ErroValidacao({"tipo": "Use ENTRADA ou SAIDA"})
    linhas = get_db().execute(
        """SELECT c.id, c.nome, c.cor, SUM(l.valor_centavos) AS total_centavos, COUNT(*) AS qtd
             FROM lancamento l JOIN categoria c ON c.id = l.categoria_id
            WHERE l.usuario_id = ? AND l.tipo = ? AND substr(l.data, 1, 7) = ?
            GROUP BY c.id ORDER BY total_centavos DESC""", (g.usuario["id"], tipo, mes)).fetchall()
    total = sum(l["total_centavos"] for l in linhas)
    return jsonify(mes=mes, tipo=tipo, total=centavos_para_reais(total), itens=[
        {**dict(l), "total": centavos_para_reais(l["total_centavos"]),
         "percentual": round(l["total_centavos"] / total * 100, 1) if total else 0} for l in linhas])


@bp.get("/por-forma-pagamento")
@login_obrigatorio
def por_forma():
    mes = mes_param(request.args.get("mes"))
    linhas = get_db().execute(
        """SELECT fp.codigo, fp.nome, SUM(l.valor_centavos) AS total_centavos, COUNT(*) AS qtd
             FROM lancamento l JOIN forma_pagamento fp ON fp.id = l.forma_pagamento_id
            WHERE l.usuario_id = ? AND l.tipo = 'SAIDA' AND substr(l.data, 1, 7) = ?
            GROUP BY fp.id ORDER BY total_centavos DESC""", (g.usuario["id"], mes)).fetchall()
    total = sum(l["total_centavos"] for l in linhas)
    return jsonify(mes=mes, total=centavos_para_reais(total), itens=[
        {**dict(l), "total": centavos_para_reais(l["total_centavos"]),
         "percentual": round(l["total_centavos"] / total * 100, 1) if total else 0} for l in linhas])


@bp.get("/evolucao")
@login_obrigatorio
def evolucao():
    ate = mes_param(request.args.get("ate"))
    n = request.args.get("meses", default=6, type=int)
    if not 1 <= n <= 24:
        raise ErroValidacao({"meses": "Entre 1 e 24"})
    a, m = map(int, ate.split("-"))
    meses = ["%04d-%02d" % somar_meses(a, m, -i) for i in range(n - 1, -1, -1)]
    linhas = get_db().execute(
        """SELECT substr(data, 1, 7) AS mes,
                  SUM(CASE WHEN tipo='ENTRADA' THEN valor_centavos ELSE 0 END) AS e,
                  SUM(CASE WHEN tipo='SAIDA' THEN valor_centavos ELSE 0 END) AS s
             FROM lancamento WHERE usuario_id = ? AND substr(data, 1, 7) BETWEEN ? AND ?
            GROUP BY mes""", (g.usuario["id"], meses[0], meses[-1])).fetchall()
    por_mes = {l["mes"]: l for l in linhas}
    return jsonify([{
        "mes": mm,
        "entradas": centavos_para_reais(por_mes[mm]["e"]) if mm in por_mes else 0,
        "saidas": centavos_para_reais(por_mes[mm]["s"]) if mm in por_mes else 0,
        "saldo": centavos_para_reais(por_mes[mm]["e"] - por_mes[mm]["s"]) if mm in por_mes else 0,
    } for mm in meses])


def _moeda_br(centavos: int) -> str:
    return f"{centavos / 100:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


@bp.get("/demonstrativo.csv")
@login_obrigatorio
def demonstrativo_csv():
    """Demonstrativo mensal em CSV com separador ';' (padrão do Excel em português)."""
    mes = mes_param(request.args.get("mes"))
    linhas = get_db().execute(
        """SELECT l.data, l.tipo, l.descricao, c.nome AS categoria, fp.nome AS forma, ca.nome AS cartao,
                  l.valor_centavos
             FROM lancamento l JOIN categoria c ON c.id = l.categoria_id
             JOIN forma_pagamento fp ON fp.id = l.forma_pagamento_id
             LEFT JOIN cartao ca ON ca.id = l.cartao_id
            WHERE l.usuario_id = ? AND substr(l.data, 1, 7) = ? ORDER BY l.data, l.id""",
        (g.usuario["id"], mes)).fetchall()
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow([f"Demonstrativo DinDin Math - {mes}", f"Gerado em {dt.date.today().strftime('%d/%m/%Y')}"])
    w.writerow([])
    w.writerow(["Data", "Tipo", "Descrição", "Categoria", "Forma de pagamento", "Cartão", "Valor (R$)"])
    ent = sai = 0
    for l in linhas:
        sinal = 1 if l["tipo"] == "ENTRADA" else -1
        ent += l["valor_centavos"] if sinal > 0 else 0
        sai += l["valor_centavos"] if sinal < 0 else 0
        w.writerow([dt.date.fromisoformat(l["data"]).strftime("%d/%m/%Y"), "Entrada" if sinal > 0 else "Saída",
                    l["descricao"], l["categoria"], l["forma"], l["cartao"] or "", _moeda_br(sinal * l["valor_centavos"])])
    w.writerow([])
    w.writerow(["", "", "Total de entradas", "", "", "", _moeda_br(ent)])
    w.writerow(["", "", "Total de saídas", "", "", "", _moeda_br(-sai)])
    w.writerow(["", "", "Saldo do mês", "", "", "", _moeda_br(ent - sai)])
    # BOM UTF-8 para o Excel reconhecer os acentos
    return Response("﻿" + buf.getvalue(), mimetype="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f"attachment; filename=demonstrativo-{mes}.csv"})
