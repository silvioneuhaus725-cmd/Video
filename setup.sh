#!/usr/bin/env bash
# Installiert die kostenlose Sprachausgabe (Piper + Stimme "Thorsten" high, Lizenz CC0).
set -euo pipefail
pip install -q piper-tts numpy pillow
VOICE_DIR=${VOICE_DIR:-/tmp/claude-0/voices}
BASE=https://huggingface.co/rhasspy/piper-voices/resolve/main/de/de_DE/thorsten/high
mkdir -p "$VOICE_DIR"
for f in de_DE-thorsten-high.onnx de_DE-thorsten-high.onnx.json; do
  [ -s "$VOICE_DIR/$f" ] || curl -sSfL -o "$VOICE_DIR/$f" "$BASE/$f"
done
echo "Setup fertig."
