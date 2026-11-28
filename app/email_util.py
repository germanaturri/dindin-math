"""Envio de e-mails (usado na recuperação de senha).

Se as variáveis DINDIN_SMTP_* estiverem configuradas, o e-mail é enviado por
SMTP (ex.: Gmail com "senha de app", Outlook, Mailtrap). Sem SMTP o sistema
funciona em MODO DEMONSTRAÇÃO: o link é mostrado no terminal do servidor e
devolvido pela API, para que o fluxo possa ser testado sem servidor de e-mail.
"""
import os
import smtplib
from email.message import EmailMessage

from flask import current_app


def smtp_configurado() -> bool:
    return bool(os.environ.get("DINDIN_SMTP_HOST"))


def modo_demonstracao() -> bool:
    """Ligado por padrão quando não há SMTP; pode ser forçado com DINDIN_MODO_DEMO=0/1."""
    valor = os.environ.get("DINDIN_MODO_DEMO")
    if valor is not None:
        return valor == "1"
    return not smtp_configurado()


def enviar_email(destinatario: str, assunto: str, texto: str) -> bool:
    """Envia o e-mail; devolve True se enviou por SMTP, False se só registrou no log."""
    if not smtp_configurado():
        current_app.logger.warning("[DinDin Math] E-mail NÃO enviado (SMTP não configurado). "
                                   "Para: %s | Assunto: %s\n%s", destinatario, assunto, texto)
        print(f"\n=== E-MAIL (modo demonstração) para {destinatario} ===\n{assunto}\n\n{texto}\n", flush=True)
        return False
    msg = EmailMessage()
    msg["Subject"] = assunto
    msg["From"] = os.environ.get("DINDIN_SMTP_REMETENTE", os.environ.get("DINDIN_SMTP_USUARIO", "dindin@localhost"))
    msg["To"] = destinatario
    msg.set_content(texto)
    host = os.environ["DINDIN_SMTP_HOST"]
    porta = int(os.environ.get("DINDIN_SMTP_PORTA", "587"))
    try:
        with smtplib.SMTP(host, porta, timeout=15) as smtp:
            smtp.starttls()
            if os.environ.get("DINDIN_SMTP_USUARIO"):
                smtp.login(os.environ["DINDIN_SMTP_USUARIO"], os.environ.get("DINDIN_SMTP_SENHA", ""))
            smtp.send_message(msg)
        return True
    except (OSError, smtplib.SMTPException) as erro:
        # não derruba a requisição: registra no log do servidor (onde o link pode ser consultado)
        current_app.logger.error("[DinDin Math] Falha ao enviar e-mail para %s: %s\n%s", destinatario, erro, texto)
        return False
