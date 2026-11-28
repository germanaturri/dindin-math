"""Faturas do cartão de crédito (UC10 - Consultar faturas, UC11 - Marcar fatura como paga)."""
import datetime as dt

from flask import Blueprint, g, jsonify, request

from ..auth import login_obrigatorio
from ..db import get_db, linha_para_dict, linhas_para_lista
from ..erros import ErroApi, NaoEncontrado
from ..servicos.faturas import status_calculado
from ..validacao import centavos_para_reais, data_iso, verificar
from .cartoes import buscar as buscar_cartao
from .lancamentos import SQL_BASE, _formatar as formatar_lancamento

bp = Blueprint("faturas", __name__, url_prefix="/api")

SQL_FATURA = """
SELECT v.fatura_id AS id, v.cartao_id, c.nome AS cartao, v.mes_referencia, v.data_fechamento,
       v.data_vencimento, v.status, f.data_pagamento, v.total_centavos, v.qtd_lancamentos
  FROM vw_fatura_total v
  JOIN fatura f ON f.id = v.fatura_id
  JOIN cartao c ON c.id = v.cartao_id
 WHERE v.usuario_id = ?"""


def _formatar(f: dict) -> dict:
    f["status"] = status_calculado(f)
    f["total"] = centavos_para_reais(f["total_centavos"])
    return f


def buscar(fatura_id) -> dict:
    linha = get_db().execute(SQL_FATURA + " AND v.fatura_id = ?", (g.usuario["id"], fatura_id)).fetchone()
    if linha is None:
        raise NaoEncontrado("Fatura")
    return _formatar(linha_para_dict(linha))


@bp.get("/cartoes/<int:cartao_id>/faturas")
@login_obrigatorio
def listar(cartao_id):
    buscar_cartao(cartao_id)          # garante que o cartão é do usuário
    linhas = get_db().execute(SQL_FATURA + " AND v.cartao_id = ? ORDER BY v.mes_referencia DESC",
                              (g.usuario["id"], cartao_id)).fetchall()
    return jsonify([_formatar(f) for f in linhas_para_lista(linhas)])


@bp.get("/faturas/<int:fatura_id>")
@login_obrigatorio
def obter(fatura_id):
    fatura = buscar(fatura_id)
    itens = get_db().execute(SQL_BASE + " AND l.fatura_id = ? ORDER BY l.data, l.id",
                             (g.usuario["id"], fatura_id)).fetchall()
    fatura["lancamentos"] = [formatar_lancamento(l) for l in linhas_para_lista(itens)]
    return jsonify(fatura)


@bp.post("/faturas/<int:fatura_id>/pagar")
@login_obrigatorio
def pagar(fatura_id):
    fatura = buscar(fatura_id)
    if fatura["status"] == "PAGA":
        raise ErroApi("Esta fatura já está paga", 409)
    if fatura["qtd_lancamentos"] == 0:
        raise ErroApi("Fatura sem lançamentos", 409)
    dados = request.get_json(silent=True) or {}
    erros = {}
    data = data_iso(dados, "data_pagamento", erros, obrigatorio=False) or dt.date.today().isoformat()
    verificar(erros)
    db = get_db()
    db.execute("UPDATE fatura SET status = 'PAGA', data_pagamento = ? WHERE id = ?", (data, fatura_id))
    db.commit()
    return jsonify(mensagem="Fatura marcada como paga", fatura=buscar(fatura_id))


@bp.post("/faturas/<int:fatura_id>/reabrir")
@login_obrigatorio
def reabrir(fatura_id):
    fatura = buscar(fatura_id)
    if fatura["status"] != "PAGA":
        raise ErroApi("A fatura não está paga", 409)
    db = get_db()
    db.execute("UPDATE fatura SET status = 'ABERTA', data_pagamento = NULL WHERE id = ?", (fatura_id,))
    db.commit()
    return jsonify(mensagem="Pagamento desfeito", fatura=buscar(fatura_id))
