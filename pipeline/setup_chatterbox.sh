#!/usr/bin/env bash
# Installiert die Chatterbox-Stimme (MIT-Lizenz, lokal, kostenlos) in eine eigene venv.
set -euo pipefail
V=${CB_VENV:-/home/user/cbenv}
[ -x "$V/bin/python" ] && "$V/bin/python" -c "import chatterbox" 2>/dev/null && exit 0
python3 -m venv "$V"
"$V/bin/pip" install -q --upgrade pip
"$V/bin/pip" install -q chatterbox-tts "setuptools<81"
