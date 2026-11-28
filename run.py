"""Ponto de entrada do DinDin Math.

O sistema roda no próprio computador: não é preciso hospedar nada.

Uso:
    python run.py                  -> inicia em http://127.0.0.1:5000 e abre o navegador
    python run.py --reset-db       -> recria o banco com os dados de exemplo e inicia
    python run.py --sem-navegador  -> inicia sem abrir o navegador

Atalhos: iniciar_windows.bat (Windows) ou iniciar_linux_mac.sh (Linux/macOS)
fazem tudo sozinhos: criam o ambiente, instalam as dependências e iniciam.
"""
import os
import sys

if sys.version_info < (3, 10):
    sys.exit("O DinDin Math precisa do Python 3.10 ou mais novo. "
             "Versão encontrada: " + sys.version.split()[0])

try:
    import flask  # noqa: F401
except ImportError:
    sys.exit("O Flask não está instalado. Rode:  python -m pip install -r requirements.txt\n"
             "(ou use o atalho iniciar_windows.bat / iniciar_linux_mac.sh, que instala sozinho)")

import socket
import threading
import webbrowser


def carregar_env(caminho):
    """Lê o arquivo .env (opcional) e define as variáveis que ainda não existirem."""
    if not os.path.exists(caminho):
        return
    with open(caminho, encoding="utf-8") as arq:
        for linha in arq:
            linha = linha.strip()
            if not linha or linha.startswith("#") or "=" not in linha:
                continue
            nome, valor = linha.split("=", 1)
            if valor.strip():
                os.environ.setdefault(nome.strip(), valor.strip())


PASTA = os.path.dirname(os.path.abspath(__file__))
os.chdir(PASTA)
carregar_env(os.path.join(PASTA, ".env"))

from app import create_app  # noqa: E402
from app.db import criar_banco  # noqa: E402

app = create_app()

if __name__ == "__main__":
    with app.app_context():
        if "--reset-db" in sys.argv or not os.path.exists(app.config["DATABASE"]):
            criar_banco(com_dados_exemplo=True)
            print("Banco de dados criado com dados de exemplo.")

    host = os.environ.get("DINDIN_HOST", "127.0.0.1")
    porta = int(os.environ.get("DINDIN_PORTA", "5000"))
    # a porta 5000 pode estar ocupada (no macOS, pelo AirPlay): procura a próxima livre
    for tentativa in range(porta, porta + 20):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", tentativa)) != 0:
                porta = tentativa
                break
    debug = os.environ.get("DINDIN_DEBUG") == "1"
    endereco = f"http://127.0.0.1:{porta}"

    print("=" * 60)
    print(" DinDin Math rodando em:", endereco)
    print(" Conta de demonstração: demo@dindin.com  /  senha: Demo1234")
    print(" Para encerrar, feche esta janela ou aperte Ctrl+C.")
    print("=" * 60)

    abrir = "--sem-navegador" not in sys.argv and os.environ.get("DINDIN_ABRIR_NAVEGADOR", "1") == "1"
    # com o debug ligado o Flask reinicia o processo; abre o navegador só uma vez
    if abrir and os.environ.get("WERKZEUG_RUN_MAIN") is None:
        threading.Timer(1.5, lambda: webbrowser.open(endereco)).start()

    app.run(host=host, port=porta, debug=debug)
