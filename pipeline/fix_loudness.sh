#!/bin/bash
# Lautheit eines fertigen Videos auf ca. -14 LUFS bringen (Video wird kopiert, nicht neu kodiert).
set -e
in="$1"; tmp="${in%.mp4}.fix.mp4"
ffmpeg -loglevel error -y -i "$in" -c:v copy \
  -af "acompressor=threshold=-20dB:ratio=3:attack=5:release=120:makeup=2,alimiter=limit=0.7:level=false,loudnorm=I=-14:TP=-1.5:LRA=11" \
  -c:a aac -b:a 192k -ar 48000 -movflags +faststart "$tmp"
mv "$tmp" "$in"
