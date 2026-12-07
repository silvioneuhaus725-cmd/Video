#!/bin/bash
# Macht die Video-Pipeline in jeder Cloud-Sitzung sofort lauffähig:
# ffmpeg, Python-Pakete (Piper, faster-whisper), Stimmen, Whisper-Modell. 3D: Playwright ist vorinstalliert.
set -euo pipefail
if [ "${CLAUDE_CODE_REMOTE:-}" != "true" ]; then exit 0; fi
cd "${CLAUDE_PROJECT_DIR:-.}"

if ! command -v ffmpeg >/dev/null; then apt-get update; apt-get install -y ffmpeg; fi

# Python-Pakete (System-Python), nur wenn requirements.txt oder dieses Skript sich geändert hat
pyhashes="$(python3 -I -c 'import sysconfig; print(sysconfig.get_path("purelib"))')/.session-start.sha256"
if ! sha256sum --check --status "$pyhashes" 2>/dev/null; then
  rm -f "$pyhashes"
  python3 -m pip install -q -r requirements.txt
  sha256sum .claude/hooks/session-start.sh requirements.txt > "$pyhashes" || rm -f "$pyhashes"
fi

# Modelle (Stimmen + Spracherkennung) in einem festen Cache-Ordner
CACHE="$HOME/.cache/video-pipeline"
VOICE_DIR="$CACHE/voices"; WHISPER_DIR="$CACHE/whisper"
mkdir -p "$VOICE_DIR" "$WHISPER_DIR"
HF=https://huggingface.co/rhasspy/piper-voices/resolve/main/de/de_DE
for v in thorsten/high/de_DE-thorsten-high thorsten_emotional/medium/de_DE-thorsten_emotional-medium; do
  n=$(basename "$v")
  for ext in onnx onnx.json; do
    [ -s "$VOICE_DIR/$n.$ext" ] || curl -sSfL --retry 3 -o "$VOICE_DIR/$n.$ext" "$HF/$v.$ext"
  done
done
if [ ! -d "$WHISPER_DIR/models--Systran--faster-whisper-base/snapshots" ]; then
  HF_HUB_DISABLE_XET=1 python3 -c "from faster_whisper import WhisperModel; WhisperModel('base', device='cpu', compute_type='int8', download_root='$WHISPER_DIR')"
fi

if [ -n "${CLAUDE_ENV_FILE:-}" ]; then
  {
    echo "export VOICE_DIR=\"$VOICE_DIR\""
    echo "export WHISPER_DIR=\"$WHISPER_DIR\""
    echo "export HF_HUB_DISABLE_XET=1"
  } >> "$CLAUDE_ENV_FILE"
fi
