#!/usr/bin/env bash
# DinDin Math - inicia o sistema no Linux ou macOS:  bash iniciar_linux_mac.sh
# Na primeira vez cria o ambiente virtual e instala as dependências (precisa de internet).
set -e
cd "$(dirname "$0")"

PY=""
for c in python3 python; do
  if command -v "$c" >/dev/null 2>&1; then PY="$c"; break; fi
done
if [ -z "$PY" ]; then
  echo "[ERRO] Python não encontrado. Instale o Python 3.10 ou mais novo: https://www.python.org/downloads/"
  exit 1
fi

if [ ! -x ".venv/bin/python" ]; then
  echo "Criando o ambiente virtual .venv ..."
  "$PY" -m venv .venv
fi

echo "Conferindo as dependências ..."
.venv/bin/python -m pip install --disable-pip-version-check -q -r requirements.txt
exec .venv/bin/python run.py "$@"
