"""DinDin Math - fábrica da aplicação Flask.

A aplicação expõe uma API REST em /api/* (JSON) e serve o front-end
estático (HTML, CSS e JavaScript) da pasta app/static.
"""
import datetime as dt
import os
import secrets

from flask import Flask, jsonify, redirect, send_from_directory

from . import db, seguranca
from .erros import registrar_tratadores_de_erro


def _chave_secreta(pasta: str) -> str:
    """Chave que assina o cookie de sessão, gerada uma vez por instalação.

    Fica em instance/chave_secreta (fora do Git). Assim cada cópia do sistema tem a
    sua chave: um login feito em outra cópia não vale aqui, e ninguém consegue forjar
    sessões a partir do código público.
    """
    caminho = os.path.join(pasta, "chave_secreta")
    try:
        with open(caminho, encoding="utf-8") as arq:
            chave = arq.read().strip()
        if chave:
            return chave
    except OSError:
        pass
    chave = secrets.token_hex(32)
    try:
        os.makedirs(pasta, exist_ok=True)
        with open(caminho, "w", encoding="utf-8") as arq:
            arq.write(chave)
    except OSError:
        pass   # sem permissão de escrita: usa a chave só nesta execução
    return chave


def create_app(config: dict | None = None) -> Flask:
    app = Flask(__name__, static_folder="static", static_url_path="/static")

    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    app.config.update(
        # Parâmetros de conexão/configuração (podem vir de variáveis de ambiente)
        DATABASE=os.environ.get("DINDIN_DB", os.path.join(raiz, "instance", "dindin.db")),
        SECRET_KEY=os.environ.get("DINDIN_SECRET_KEY") or _chave_secreta(os.path.join(raiz, "instance")),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("DINDIN_HTTPS") == "1",   # ligar quando usar HTTPS
        PERMANENT_SESSION_LIFETIME=dt.timedelta(hours=8),              # sessão expira em 8 h
        JSON_SORT_KEYS=False,
        SCRIPTS_SQL=os.path.join(raiz, "database"),
    )
    if config:
        app.config.update(config)

    db.init_app(app)
    seguranca.init_app(app)
    registrar_tratadores_de_erro(app)

    from .auth import bp as auth_bp
    from .api.categorias import bp as categorias_bp
    from .api.formas_pagamento import bp as formas_bp
    from .api.cartoes import bp as cartoes_bp
    from .api.lancamentos import bp as lancamentos_bp
    from .api.faturas import bp as faturas_bp
    from .api.relatorios import bp as relatorios_bp
    from .api.simulador import bp as simulador_bp

    for bp in (auth_bp, categorias_bp, formas_bp, cartoes_bp, lancamentos_bp,
               faturas_bp, relatorios_bp, simulador_bp):
        app.register_blueprint(bp)

    @app.get("/api/saude")
    def saude():
        return jsonify(status="ok", aplicacao="DinDin Math",
                       conta_demo=os.environ.get("DINDIN_MOSTRAR_DEMO", "1") == "1")

    # ---------- Front-end ----------
    paginas = os.path.join(app.static_folder, "paginas")

    @app.get("/")
    def inicio():
        return redirect("/app/dashboard")

    @app.get("/app/<pagina>")
    def pagina(pagina):
        return send_from_directory(paginas, f"{pagina}.html")

    @app.get("/favicon.ico")
    def favicon():
        return send_from_directory(os.path.join(app.static_folder, "img"), "favicon.svg",
                                   mimetype="image/svg+xml")

    return app
