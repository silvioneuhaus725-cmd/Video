#!/usr/bin/env bash
# Installiert Chatterbox Multilingual (MIT) in eine eigene venv (braucht torch, ~3 GB).
set -euo pipefail
cd "$(dirname "$0")"
[ -d .venv-chatterbox ] || python3 -m venv .venv-chatterbox
.venv-chatterbox/bin/pip install -q chatterbox-tts "setuptools<81"
echo "Chatterbox fertig. Modell (~2 GB) lädt beim ersten Aufruf."
