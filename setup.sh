#!/usr/bin/env bash
# Installiert die kostenlose Sprachausgabe (Piper + Stimme "Thorsten", CC0).
set -euo pipefail
pip install -q piper-tts
VOICE_DIR=/tmp/claude-0/voices
if [ ! -f "$VOICE_DIR/de-thorsten-low.onnx" ]; then
  mkdir -p "$VOICE_DIR"
  curl -sSL https://github.com/rhasspy/piper/releases/download/v0.0.2/voice-de-thorsten-low.tar.gz | tar xz -C "$VOICE_DIR"
fi
echo "Setup fertig."
