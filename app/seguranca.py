"""Medidas de segurança da aplicação.

* Cabeçalhos HTTP de proteção (CSP, anti-clickjacking, anti-sniffing).
* Proteção contra CSRF: rotas que alteram dados exigem JSON. Um site
  malicioso não consegue enviar JSON para outro domínio sem a permissão
  do CORS (que não habilitamos), e o cookie de sessão é SameSite=Lax.
* Limite de tentativas de login por IP + e-mail (contra força bruta) e de
  pedidos de recuperação de senha (contra abuso do envio de e-mails).
"""
import time
from collections import defaultdict, deque

from flask import request

from .erros import ErroApi

# ação -> (janela em segundos, máximo de tentativas na janela)
LIMITES = {"login": (300, 5), "recuperacao": (900, 3)}
_tentativas: dict[str, deque] = defaultdict(deque)


def _chave(acao: str, email: str) -> str:
    return f"{acao}|{request.remote_addr}|{(email or '').strip().lower()}"


def verificar_limite(acao: str, email: str, mensagem: str):
    janela, maximo = LIMITES[acao]
    agora = time.monotonic()
    fila = _tentativas[_chave(acao, email)]
    while fila and agora - fila[0] > janela:
        fila.popleft()
    if len(fila) >= maximo:
        espera = int(janela - (agora - fila[0])) + 1
        raise ErroApi(f"{mensagem} Tente novamente em {espera} segundos.", 429)


def registrar_tentativa(acao: str, email: str):
    _tentativas[_chave(acao, email)].append(time.monotonic())


def verificar_limite_login(email: str):
    verificar_limite("login", email, "Muitas tentativas de login.")


def registrar_falha_login(email: str):
    registrar_tentativa("login", email)


def limpar_falhas_login(email: str):
    _tentativas.pop(_chave("login", email), None)


def init_app(app):
    @app.before_request
    def exigir_json_em_alteracoes():
        if (request.path.startswith("/api/") and request.method in ("POST", "PUT", "PATCH", "DELETE")
                and request.content_length and not request.is_json):
            raise ErroApi("Envie os dados em JSON (Content-Type: application/json)", 415)

    @app.after_request
    def cabecalhos(resp):
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "same-origin"
        resp.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; frame-ancestors 'none'; form-action 'self'")
        if request.path.startswith("/api/"):
            resp.headers["Cache-Control"] = "no-store"
        return resp
