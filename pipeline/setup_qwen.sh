#!/usr/bin/env bash
# Installiert die Qwen3-TTS-Stimme (Apache-2.0, lokal, kostenlos) in eine eigene venv.
set -euo pipefail
V=${QWEN_VENV:-/home/user/qwenv}
if ! { [ -x "$V/bin/python" ] && "$V/bin/python" -c "import qwen_tts" 2>/dev/null; }; then
python3 -m venv "$V"
"$V/bin/pip" install -q --upgrade pip
"$V/bin/pip" install -q qwen-tts soundfile
fi
