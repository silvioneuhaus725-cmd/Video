#!/usr/bin/env python3
"""Builds build/PumpABalloon.rbxlx from the scripts in src/.

Same file naming as Rojo:
  name.server.lua -> Script, name.client.lua -> LocalScript, name.lua -> ModuleScript
Folders under src/ are Roblox services (StarterPlayer/StarterPlayerScripts is nested).
The world itself is built by the server script when the game starts.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
OUT = os.path.join(ROOT, "build", "PumpABalloon.rbxlx")

ref_counter = [0]


def ref():
    ref_counter[0] += 1
    return f"RBX{ref_counter[0]:08X}"


def xml_escape(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def cdata(text):
    return "<![CDATA[" + text.replace("]]>", "]]]]><![CDATA[>") + "]]>"


def script_item(path, indent):
    name = os.path.basename(path)
    if name.endswith(".server.lua"):
        cls, name = "Script", name[: -len(".server.lua")]
    elif name.endswith(".client.lua"):
        cls, name = "LocalScript", name[: -len(".client.lua")]
    else:
        cls, name = "ModuleScript", name[: -len(".lua")]
    source = open(path, encoding="utf-8").read()
    pad = "  " * indent
    return (
        f'{pad}<Item class="{cls}" referent="{ref()}">\n'
        f"{pad}  <Properties>\n"
        f'{pad}    <string name="Name">{xml_escape(name)}</string>\n'
        f'{pad}    <ProtectedString name="Source">{cdata(source)}</ProtectedString>\n'
        f"{pad}  </Properties>\n"
        f"{pad}</Item>\n"
    )


def container(cls, folder, indent):
    pad = "  " * indent
    out = f'{pad}<Item class="{cls}" referent="{ref()}">\n'
    out += f'{pad}  <Properties><string name="Name">{cls}</string></Properties>\n'
    if folder and os.path.isdir(folder):
        for entry in sorted(os.listdir(folder)):
            full = os.path.join(folder, entry)
            if os.path.isdir(full):
                out += container(entry, full, indent + 1)
            elif entry.endswith(".lua"):
                out += script_item(full, indent + 1)
    out += f"{pad}</Item>\n"
    return out


def main():
    services = ["Workspace", "Lighting", "ReplicatedStorage", "ServerScriptService", "StarterGui", "StarterPlayer", "SoundService"]
    body = ""
    for svc in services:
        body += container(svc, os.path.join(SRC, svc), 1)
    doc = '<?xml version="1.0" encoding="utf-8"?>\n<roblox version="4">\n' + body + "</roblox>\n"
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(doc)
    print(f"Built {OUT} ({len(doc)} bytes)")


if __name__ == "__main__":
    sys.exit(main())
