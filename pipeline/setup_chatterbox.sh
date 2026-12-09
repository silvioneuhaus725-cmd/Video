#!/usr/bin/env bash
# Installiert die Chatterbox-Stimme (MIT-Lizenz, lokal, kostenlos) in eine eigene venv.
set -euo pipefail
V=${CB_VENV:-/home/user/cbenv}
if ! { [ -x "$V/bin/python" ] && "$V/bin/python" -c "import chatterbox" 2>/dev/null; }; then
python3 -m venv "$V"
"$V/bin/pip" install -q --upgrade pip
"$V/bin/pip" install -q chatterbox-tts "setuptools<81"
fi
# v3-Textmodell (weniger erfundenes Gebrabbel) + bewährter v2-Decoder
D=${CB_LOCAL:-/home/user/cb_v3}
[ -f "$D/t3_mtl23ls_v2.safetensors" ] || HF_HUB_DISABLE_XET=1 "$V/bin/python" - "$D" <<'PY'
import os, shutil, sys
from huggingface_hub import hf_hub_download
d = sys.argv[1]; os.makedirs(d, exist_ok=True)
for src, dst in [("t3_mtl23ls_v3.safetensors", "t3_mtl23ls_v2.safetensors"), ("s3gen.pt", "s3gen.pt"), ("ve.pt", "ve.pt"),
                 ("grapheme_mtl_merged_expanded_v1.json", "grapheme_mtl_merged_expanded_v1.json"),
                 ("conds.pt", "conds.pt"), ("Cangjie5_TC.json", "Cangjie5_TC.json")]:
    shutil.copy(hf_hub_download("ResembleAI/chatterbox", src), f"{d}/{dst}")
PY
