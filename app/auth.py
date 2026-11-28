"""Autenticação: cadastro, login, logout, sessão e recuperação de senha.

As senhas nunca são guardadas em texto puro: usamos generate_password_hash
(Werkzeug), que aplica um algoritmo de hash lento com "sal" aleatório.

Recuperação de senha ("esqueci minha senha"):
  1. O usuário informa o e-mail; o sistema gera um token aleatório,
     guarda só o HASH dele no banco (válido por 30 min) e envia o link por e-mail.
  2. Pelo link, o usuário define uma nova senha; o token é marcado como usado
     e todas as sessões abertas com a senha antiga deixam de valer.
"""
import datetime as dt
import functools
import hashlib
import os
import secrets

from flask import Blueprint, g, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from . import seguranca
from .db import get_db
from .email_util import enviar_email, modo_demonstracao
from .erros import ErroApi
from .validacao import corpo_json, email, texto, verificar

VALIDADE_TOKEN_MIN = 30

bp = Blueprint("auth", __name__, url_prefix="/api/auth")

CATEGORIAS_PADRAO = [
    ("Salário", "ENTRADA", "#059669"), ("Freelance", "ENTRADA", "#0D9488"),
    ("Outras receitas", "ENTRADA", "#65A30D"),
    ("Alimentação", "SAIDA", "#EA580C"), ("Moradia", "SAIDA", "#7C3AED"),
    ("Transporte", "SAIDA", "#2563EB"), ("Saúde", "SAIDA", "#DC2626"),
    ("Educação", "SAIDA", "#0891B2"), ("Lazer", "SAIDA", "#DB2777"),
    ("Compras", "SAIDA", "#CA8A04"), ("Outras despesas", "SAIDA", "#6B7280"),
]


def _versao_sessao(senha_hash: str) -> str:
    return hashlib.sha256(senha_hash.encode()).hexdigest()[:16]


def _iniciar_sessao(usuario_id: int, senha_hash: str):
    session.clear()
    session.permanent = True
    session["usuario_id"] = usuario_id
    session["versao"] = _versao_sessao(senha_hash)


def validar_senha(senha, erros: dict, campo: str = "senha"):
    if not isinstance(senha, str) or len(senha) < 8:
        erros[campo] = "A senha deve ter pelo menos 8 caracteres"
    elif len(senha) > 128:
        erros[campo] = "A senha deve ter no máximo 128 caracteres"
    elif senha.isdigit() or senha.isalpha():
        erros[campo] = "Use letras e números na senha"


def login_obrigatorio(view):
    """Decorador: bloqueia a rota se não houver usuário na sessão (HTTP 401)."""
    @functools.wraps(view)
    def envoltorio(*args, **kwargs):
        usuario_id = session.get("usuario_id")
        if usuario_id is None:
            raise ErroApi("Faça login para continuar", 401)
        usuario = get_db().execute(
            "SELECT id, nome, email, senha_hash FROM usuario WHERE id = ?", (usuario_id,)
        ).fetchone()
        # se a senha foi trocada (ex.: recuperação), sessões antigas deixam de valer
        if usuario is None or session.get("versao") != _versao_sessao(usuario["senha_hash"]):
            session.clear()
            raise ErroApi("Sessão expirada", 401)
        g.usuario = {"id": usuario["id"], "nome": usuario["nome"], "email": usuario["email"]}
        return view(*args, **kwargs)
    return envoltorio


@bp.post("/registrar")
def registrar():
    dados = corpo_json()
    erros = {}
    nome = texto(dados, "nome", erros, 2, 80)
    mail = email(dados, "email", erros)
    senha = dados.get("senha") or ""
    validar_senha(senha, erros)
    verificar(erros)

    db = get_db()
    if db.execute("SELECT 1 FROM usuario WHERE email = ?", (mail,)).fetchone():
        raise ErroApi("E-mail já cadastrado", 409, {"email": "E-mail já cadastrado"})
    senha_hash = generate_password_hash(senha)
    cur = db.execute(
        "INSERT INTO usuario (nome, email, senha_hash) VALUES (?, ?, ?)",
        (nome, mail, senha_hash),
    )
    usuario_id = cur.lastrowid
    # todo usuário novo já começa com categorias sugeridas
    db.executemany(
        "INSERT INTO categoria (usuario_id, nome, tipo, cor) VALUES (?, ?, ?, ?)",
        [(usuario_id, n, t, c) for n, t, c in CATEGORIAS_PADRAO],
    )
    db.commit()
    _iniciar_sessao(usuario_id, senha_hash)
    return jsonify(mensagem="Conta criada com sucesso",
                   usuario={"id": usuario_id, "nome": nome, "email": mail}), 201


@bp.post("/login")
def login():
    dados = corpo_json()
    mail = str(dados.get("email") or "").strip().lower()
    senha = str(dados.get("senha") or "")
    seguranca.verificar_limite_login(mail)
    usuario = get_db().execute(
        "SELECT id, nome, email, senha_hash FROM usuario WHERE email = ?", (mail,)
    ).fetchone()
    # mesma mensagem para e-mail inexistente e senha errada (não revela quais e-mails existem)
    if usuario is None or not check_password_hash(usuario["senha_hash"], senha):
        seguranca.registrar_falha_login(mail)
        raise ErroApi("E-mail ou senha inválidos", 401)
    seguranca.limpar_falhas_login(mail)
    _iniciar_sessao(usuario["id"], usuario["senha_hash"])
    return jsonify(mensagem="Login realizado",
                   usuario={"id": usuario["id"], "nome": usuario["nome"], "email": usuario["email"]})


@bp.post("/logout")
def logout():
    session.clear()
    return jsonify(mensagem="Sessão encerrada")


@bp.get("/me")
@login_obrigatorio
def me():
    return jsonify(usuario=g.usuario)


# ---------------------------------------------------------------------------
# Recuperação de senha
# ---------------------------------------------------------------------------
def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _agora() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _buscar_token_valido(token: str):
    if not isinstance(token, str) or not 20 <= len(token) <= 100:
        return None
    return get_db().execute(
        """SELECT r.id, r.usuario_id, u.email
             FROM recuperacao_senha r JOIN usuario u ON u.id = r.usuario_id
            WHERE r.token_hash = ? AND r.usado_em IS NULL AND r.expira_em > ?""",
        (_hash_token(token), _agora())).fetchone()


def _mascarar(mail: str) -> str:
    nome, dominio = mail.split("@", 1)
    return (nome[:2] + "***" if len(nome) > 2 else nome[0] + "***") + "@" + dominio


@bp.post("/esqueci-senha")
def esqueci_senha():
    """Gera o link de redefinição. A resposta é a mesma exista ou não o e-mail,
    para não revelar quem tem conta no sistema."""
    dados = corpo_json()
    erros = {}
    mail = email(dados, "email", erros)
    verificar(erros)
    seguranca.verificar_limite("recuperacao", mail, "Muitos pedidos de recuperação.")
    seguranca.registrar_tentativa("recuperacao", mail)
    resposta = {"mensagem": "Se o e-mail estiver cadastrado, você receberá um link para criar uma nova senha. "
                            f"O link vale {VALIDADE_TOKEN_MIN} minutos."}
    db = get_db()
    usuario = db.execute("SELECT id, nome FROM usuario WHERE email = ?", (mail,)).fetchone()
    if usuario is None:
        return jsonify(resposta)

    token = secrets.token_urlsafe(32)               # 256 bits aleatórios
    expira = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=VALIDADE_TOKEN_MIN)).strftime("%Y-%m-%d %H:%M:%S")
    # um pedido novo invalida os anteriores ainda não usados
    db.execute("UPDATE recuperacao_senha SET usado_em = ? WHERE usuario_id = ? AND usado_em IS NULL",
               (_agora(), usuario["id"]))
    db.execute("INSERT INTO recuperacao_senha (usuario_id, token_hash, expira_em) VALUES (?, ?, ?)",
               (usuario["id"], _hash_token(token), expira))
    db.commit()
    base = os.environ.get("DINDIN_URL_BASE") or request.host_url   # endereço em que o sistema está rodando
    link = f"{base.rstrip('/')}/app/redefinir-senha?token={token}"
    enviar_email(
        mail, "DinDin Math - redefinição de senha",
        f"Olá, {usuario['nome']}!\n\nRecebemos um pedido para redefinir a sua senha do DinDin Math.\n"
        f"Para criar uma nova senha, acesse o link abaixo (válido por {VALIDADE_TOKEN_MIN} minutos):\n\n{link}\n\n"
        "Se você não fez este pedido, ignore este e-mail: sua senha continua a mesma.")
    if modo_demonstracao():
        resposta["link_demonstracao"] = link
        resposta["aviso"] = "Modo demonstração (sem servidor de e-mail): o link é exibido aqui e no terminal."
    return jsonify(resposta)


@bp.get("/redefinir-senha/validar")
def validar_token():
    linha = _buscar_token_valido(request.args.get("token", ""))
    if linha is None:
        raise ErroApi("Link inválido ou expirado. Peça um novo link de recuperação.", 400)
    return jsonify(valido=True, email=_mascarar(linha["email"]))


@bp.post("/redefinir-senha")
def redefinir_senha():
    dados = corpo_json()
    linha = _buscar_token_valido(dados.get("token", ""))
    if linha is None:
        raise ErroApi("Link inválido ou expirado. Peça um novo link de recuperação.", 400)
    erros = {}
    validar_senha(dados.get("senha"), erros)
    verificar(erros)
    db = get_db()
    db.execute("UPDATE usuario SET senha_hash = ? WHERE id = ?",
               (generate_password_hash(dados["senha"]), linha["usuario_id"]))
    db.execute("UPDATE recuperacao_senha SET usado_em = ? WHERE usuario_id = ? AND usado_em IS NULL",
               (_agora(), linha["usuario_id"]))
    db.commit()
    seguranca.limpar_falhas_login(linha["email"])   # libera o login, caso estivesse bloqueado
    session.clear()
    return jsonify(mensagem="Senha redefinida com sucesso. Faça login com a nova senha.")
