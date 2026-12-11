# Pump a Balloon! 🎈 (Roblox-Spiel)

**Idee:** Pumpe deinen Ballon auf, flieg damit in den Himmel und fang Sky-Pets.
Je höher du fliegst, desto seltener die Pets: Wiese → Wolken → Gewitter → Weltall → Mond → Candy-Galaxie.
Deine Pets stehen in deinem Gehege und verdienen jede Sekunde Geld. Mit dem Geld kaufst du eine stärkere Pumpe
und einen größeren Ballon, damit fliegst du noch höher, und so weiter.

## Spielablauf
1. **PUMPEN**: auf den PUMP-Knopf klicken oder gedrückt halten (oder irgendwo in die Welt klicken / Taste E)
2. **LAUNCH** (oder Taste F): der Ballon trägt dich hoch, die Höhe hängt von der Luft ab
3. Oben fängst du ein **Pet** aus der höchsten Zone, die du erreicht hast (selten: **Golden** x3, **Rainbow** x10)
4. Die besten Pets kommen automatisch ins **Gehege** und verdienen Geld
5. **SHOP**: Pump Power, Balloon Size, Pen Slots
6. **GIFTS**: Geschenke fürs Spielen (nach 1, 3, 5 … 45 Minuten): Geld oder 3x Glück für die nächsten Flüge
7. **REBIRTH** (ab 1 Mio. $): Geld, Luft und Upgrades werden zurückgesetzt, die Pets bleiben.
   Jeder Rebirth gibt dauerhaft +50 % Geld und +25 % Luft.

24 Pets in 6 Zonen, darunter das geheime **Balloon God** (0,1 %).

## Ausprobieren
1. Roblox Studio öffnen → **File → Open from File** → `build/PumpABalloon.rbxlx`
2. Oben auf **Play** drücken

Die ganze Welt wird beim Start vom Server-Skript gebaut, deshalb ist der Editor vor dem Drücken auf Play fast leer.

## Damit Speichern funktioniert
Game Settings → Security → **Enable Studio Access to API Services** einschalten.
Im veröffentlichten Spiel funktioniert Speichern automatisch.

## Geld verdienen (Gamepasses)
1. Spiel veröffentlichen
2. Auf create.roblox.com → dein Spiel → **Monetization → Passes**: 4 Pässe anlegen
   - **2x Air**: Vorschlag 149 Robux
   - **2x Cash**: Vorschlag 199 Robux
   - **Lucky Balloon**: Vorschlag 299 Robux
   - **Auto Pump**: Vorschlag 199 Robux
3. Die IDs der Pässe in `src/ReplicatedStorage/Config.lua` bei `Config.GamePasses` eintragen
   (oder Claude geben, dann trägt Claude sie ein)

## Für Entwickler
- Code: `src/` (gleiche Struktur wie bei Rojo, `default.project.json` liegt dabei)
- Neu bauen: `python3 tools/build_place.py` → `build/PumpABalloon.rbxlx`
- Schneller Code-Check: `python3 tools/check_lua.py $(find src -name "*.lua")`
- Balance (Preise, Pets, Höhen): alles in `src/ReplicatedStorage/Config.lua`
