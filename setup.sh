#!/usr/bin/env bash
# Installiert Stimme (Piper "Thorsten" high, CC0) und Spracherkennung für Wort-Timing (faster-whisper).
set -euo pipefail
pip install -q piper-tts numpy pillow faster-whisper
VOICE_DIR=${VOICE_DIR:-/tmp/claude-0/voices}
BASE=https://huggingface.co/rhasspy/piper-voices/resolve/main/de/de_DE/thorsten/high
mkdir -p "$VOICE_DIR"
for f in de_DE-thorsten-high.onnx de_DE-thorsten-high.onnx.json; do
  [ -s "$VOICE_DIR/$f" ] || curl -sSfL -o "$VOICE_DIR/$f" "$BASE/$f"
done
HF_HUB_DISABLE_XET=1 python3 -c "from faster_whisper import WhisperModel; WhisperModel('base', device='cpu', compute_type='int8', download_root='${WHISPER_DIR:-/tmp/claude-0/whisper}')"
# Neue Standard-Stimme (Chatterbox, tief/dunkel). Ohne sie: TTS_ENGINE=piper
"$(dirname "$0")/setup_chatterbox.sh"
echo "Setup fertig."
