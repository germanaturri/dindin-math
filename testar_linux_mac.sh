#!/usr/bin/env bash
# DinDin Math - roda os testes automatizados (pytest):  bash testar_linux_mac.sh
set -e
cd "$(dirname "$0")"
if [ ! -x ".venv/bin/python" ]; then
  echo "Rode primeiro:  bash iniciar_linux_mac.sh  (uma vez, para criar o ambiente)"
  exit 1
fi
exec .venv/bin/python -m pytest -v
