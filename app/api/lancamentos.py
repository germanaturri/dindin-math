"""Lançamentos de entradas e saídas (UC06, UC07 e UC09)."""
import datetime as dt
import uuid

from flask import Blueprint, g, jsonify, request

from ..auth import login_obrigatorio
from ..db import get_db, linha_para_dict, linhas_para_lista
from ..erros import ErroApi, ErroValidacao, NaoEncontrado
from ..servicos.faturas import dividir_parcelas, obter_ou_criar_fatura, somar_meses_data
from ..validacao import (centavos_para_reais, corpo_json, data_iso, dinheiro_em_centavos,
                         inteiro, mes_param, opcao, texto, verificar)

bp = Blueprint("lancamentos", __name__, url_prefix="/api/lancamentos")
TIPOS = ("ENTRADA", "SAIDA")

SQL_BASE = """
SELECT l.id, l.tipo, l.descricao, l.valor_centavos, l.data, l.observacao,
       l.parcela_numero, l.parcela_total, l.grupo_parcelamento,
       l.categoria_id, c.nome AS categoria, c.cor AS categoria_cor,
       l.forma_pagamento_id, fp.codigo AS forma_codigo, fp.nome AS forma_pagamento,
       l.cartao_id, ca.nome AS cartao, l.fatura_id, f.mes_referencia AS fatura_mes
  FROM lancamento l
  JOIN categoria c        ON c.id = l.categoria_id
  JOIN forma_pagamento fp ON fp.id = l.forma_pagamento_id
  LEFT JOIN cartao ca     ON ca.id = l.cartao_id
  LEFT JOIN fatura f      ON f.id = l.fatura_id
 WHERE l.usuario_id = ?"""


def _formatar(l: dict) -> dict:
    l["valor"] = centavos_para_reais(l["valor_centavos"])
    return l


def buscar(lancamento_id) -> dict:
    linha = get_db().execute(SQL_BASE + " AND l.id = ?", (g.usuario["id"], lancamento_id)).fetchone()
    if linha is None:
        raise NaoEncontrado("Lançamento")
    return _formatar(linha_para_dict(linha))


@bp.get("")
@login_obrigatorio
def listar():
    """Extrato com filtros: ?mes=AAAA-MM&tipo=&categoria_id=&forma=&cartao_id=&busca="""
    sql, params = SQL_BASE, [g.usuario["id"]]
    a = request.args
    if a.get("mes") != "todos":
        mes = mes_param(a.get("mes"))
        sql += " AND substr(l.data, 1, 7) = ?"
        params.append(mes)
    if a.get("tipo"):
        if a["tipo"].upper() not in TIPOS:
            raise ErroValidacao({"tipo": "Use ENTRADA ou SAIDA"})
        sql += " AND l.tipo = ?"; params.append(a["tipo"].upper())
    if a.get("categoria_id"):
        sql += " AND l.categoria_id = ?"; params.append(a.get("categoria_id", type=int))
    if a.get("forma"):
        sql += " AND fp.codigo = ?"; params.append(a["forma"].upper())
    if a.get("cartao_id"):
        sql += " AND l.cartao_id = ?"; params.append(a.get("cartao_id", type=int))
    if a.get("busca"):
        sql += " AND l.descricao LIKE ?"; params.append(f"%{a['busca'].strip()}%")
    sql += " ORDER BY l.data DESC, l.id DESC"
    itens = [_formatar(l) for l in linhas_para_lista(get_db().execute(sql, params).fetchall())]
    entradas = sum(l["valor_centavos"] for l in itens if l["tipo"] == "ENTRADA")
    saidas = sum(l["valor_centavos"] for l in itens if l["tipo"] == "SAIDA")
    return jsonify(itens=itens, totais={
        "entradas": centavos_para_reais(entradas),
        "saidas": centavos_para_reais(saidas),
        "saldo": centavos_para_reais(entradas - saidas),
        "quantidade": len(itens),
    })


@bp.get("/<int:lancamento_id>")
@login_obrigatorio
def obter(lancamento_id):
    return jsonify(buscar(lancamento_id))


def _validar(dados: dict) -> dict:
    """Valida o payload e resolve categoria, forma de pagamento e cartão."""
    db, uid = get_db(), g.usuario["id"]
    erros = {}
    v = {
        "tipo": opcao(dados, "tipo", erros, TIPOS),
        "descricao": texto(dados, "descricao", erros, 2, 120),
        "valor_centavos": dinheiro_em_centavos(dados, "valor", erros),
        "data": data_iso(dados, "data", erros),
        "categoria_id": inteiro(dados, "categoria_id", erros, 1),
        "forma_pagamento_id": inteiro(dados, "forma_pagamento_id", erros, 1),
        "observacao": texto(dados, "observacao", erros, 0, 255, obrigatorio=False),
        "cartao": None,
        "parcelas": 1,
    }
    if v["categoria_id"]:
        cat = db.execute("SELECT tipo FROM categoria WHERE id = ? AND usuario_id = ?",
                         (v["categoria_id"], uid)).fetchone()
        if cat is None:
            erros["categoria_id"] = "Categoria não encontrada"
        elif v["tipo"] and cat["tipo"] != v["tipo"]:
            erros["categoria_id"] = "Categoria não corresponde ao tipo do lançamento"
    forma = None
    if v["forma_pagamento_id"]:
        forma = db.execute("SELECT codigo, exige_cartao FROM forma_pagamento WHERE id = ?",
                           (v["forma_pagamento_id"],)).fetchone()
        if forma is None:
            erros["forma_pagamento_id"] = "Forma de pagamento inválida"
    if forma and forma["exige_cartao"]:
        if v["tipo"] == "ENTRADA":
            erros["forma_pagamento_id"] = "Entradas não podem ser lançadas no cartão de crédito"
        cartao_id = inteiro(dados, "cartao_id", erros, 1)
        if cartao_id:
            cartao = db.execute(
                "SELECT id, dia_fechamento, dia_vencimento, ativo FROM cartao WHERE id = ? AND usuario_id = ?",
                (cartao_id, uid)).fetchone()
            if cartao is None:
                erros["cartao_id"] = "Cartão não encontrado"
            elif not cartao["ativo"]:
                erros["cartao_id"] = "Cartão desativado"
            else:
                v["cartao"] = dict(cartao)
        v["parcelas"] = inteiro(dados, "parcelas", erros, 1, 48, obrigatorio=False, padrao=1) or 1
    elif dados.get("parcelas") not in (None, "", 1, "1"):
        erros["parcelas"] = "Parcelamento só é permitido no cartão de crédito"
    if (v["valor_centavos"] and v["parcelas"] > 1 and v["valor_centavos"] < v["parcelas"]):
        erros["parcelas"] = "Valor pequeno demais para essa quantidade de parcelas"
    verificar(erros)
    return v


@bp.post("")
@login_obrigatorio
def criar():
    """Registra o lançamento. Compras parceladas no crédito geram uma linha por parcela,
    cada uma com a data do seu mês e associada à fatura em que cai."""
    v = _validar(corpo_json())
    db = get_db()
    data = dt.date.fromisoformat(v["data"])
    n = v["parcelas"] if v["cartao"] else 1
    valores = dividir_parcelas(v["valor_centavos"], n)
    grupo = uuid.uuid4().hex[:12] if n > 1 else None
    ids = []
    try:
        for i, valor in enumerate(valores, start=1):
            cartao_id = fatura_id = None
            if v["cartao"]:
                cartao_id = v["cartao"]["id"]
                fatura_id = obter_ou_criar_fatura(db, v["cartao"], data, parcela=i)
            descricao = f"{v['descricao']} ({i}/{n})" if n > 1 else v["descricao"]
            cur = db.execute(
                """INSERT INTO lancamento (usuario_id, tipo, descricao, valor_centavos, data, categoria_id,
                                           forma_pagamento_id, cartao_id, fatura_id, parcela_numero,
                                           parcela_total, grupo_parcelamento, observacao)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (g.usuario["id"], v["tipo"], descricao, valor, somar_meses_data(data, i - 1).isoformat(),
                 v["categoria_id"], v["forma_pagamento_id"], cartao_id, fatura_id, i, n, grupo, v["observacao"]))
            ids.append(cur.lastrowid)
        db.commit()                       # tudo ou nada: transação única
    except Exception:
        db.rollback()
        raise
    msg = f"Compra registrada em {n} parcelas" if n > 1 else "Lançamento registrado"
    return jsonify(mensagem=msg, lancamentos=[buscar(i) for i in ids]), 201


@bp.put("/<int:lancamento_id>")
@login_obrigatorio
def atualizar(lancamento_id):
    atual = buscar(lancamento_id)
    dados = {**{"tipo": atual["tipo"], "descricao": atual["descricao"], "valor": atual["valor"],
                "data": atual["data"], "categoria_id": atual["categoria_id"],
                "forma_pagamento_id": atual["forma_pagamento_id"], "cartao_id": atual["cartao_id"],
                "observacao": atual["observacao"]}, **corpo_json()}
    if atual["parcela_total"] > 1:
        mudou = [c for c in ("tipo", "forma_pagamento_id", "cartao_id", "data")
                 if str(dados[c]) != str(atual[c])]
        centavos = dinheiro_em_centavos(dados, "valor", {})
        if mudou or centavos != atual["valor_centavos"] or str(dados.get("parcelas", 1)) not in ("1", str(atual["parcela_total"])):
            raise ErroApi("Em compras parceladas só é possível editar descrição, categoria e observação. "
                          "Para mudar valor, data ou cartão, exclua a compra e lance novamente.", 409)
    dados.pop("parcelas", None)
    v = _validar(dados)
    db = get_db()
    cartao_id = fatura_id = None
    if v["cartao"]:
        cartao_id = v["cartao"]["id"]
        fatura_id = (atual["fatura_id"] if atual["parcela_total"] > 1 else
                     obter_ou_criar_fatura(db, v["cartao"], dt.date.fromisoformat(v["data"])))
    db.execute(
        """UPDATE lancamento SET tipo=?, descricao=?, valor_centavos=?, data=?, categoria_id=?,
                  forma_pagamento_id=?, cartao_id=?, fatura_id=?, observacao=?
            WHERE id = ? AND usuario_id = ?""",
        (v["tipo"], v["descricao"], v["valor_centavos"], v["data"], v["categoria_id"],
         v["forma_pagamento_id"], cartao_id, fatura_id, v["observacao"], lancamento_id, g.usuario["id"]))
    db.commit()
    return jsonify(buscar(lancamento_id))


@bp.delete("/<int:lancamento_id>")
@login_obrigatorio
def excluir(lancamento_id):
    """Exclui um lançamento. Com ?grupo=1, exclui todas as parcelas da mesma compra."""
    atual = buscar(lancamento_id)
    db = get_db()
    if request.args.get("grupo") == "1" and atual["grupo_parcelamento"]:
        cur = db.execute("DELETE FROM lancamento WHERE grupo_parcelamento = ? AND usuario_id = ?",
                         (atual["grupo_parcelamento"], g.usuario["id"]))
        db.commit()
        return jsonify(mensagem=f"{cur.rowcount} parcelas excluídas")
    db.execute("DELETE FROM lancamento WHERE id = ? AND usuario_id = ?", (lancamento_id, g.usuario["id"]))
    db.commit()
    return jsonify(mensagem="Lançamento excluído")
