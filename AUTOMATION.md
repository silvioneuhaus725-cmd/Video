# Runbook: TikTok-Kanal „Warum eigentlich?“ (@warum.eigentlichnicht)

Ziel: bis Juni 2027 mindestens 2.000 € über das TikTok Creator Rewards Program
(10.000 Follower, 100.000 Aufrufe in 30 Tagen, nur Videos über 1 Minute zählen).
**Nur TikTok. Jedes Video über 60 s (ideal 63–80 s). Fokus: Follower.**

**Zuerst `agents/BESTES-ICH.md` lesen** (Entscheidungsregeln, Agenten-Rollen, Entscheidungs-Log).
Themenvorrat: `content/backlog.json`.

## Feste Werte
- Metricool blogId `8356699`, Zeitzone Europe/Berlin. Free-Plan: 20 Posts pro Monat und Netzwerk.
- Video-URL für Metricool (Drive-Connector nimmt nur ca. 7,5 MB, deshalb Repo):
  `https://raw.githubusercontent.com/silvioneuhaus725-cmd/Video/ccr-3747ec96-lh7n9t/media/<id>.mp4`
- Posting: 1–2 Posts pro Tag zwischen 18 und 21 Uhr; neue Formate um 20:00 (bzw. 20:30, wenn um
  18:30 schon ein Alltag-Video liegt). Nächster Überleben-Teil 1–2 Tage nach dem vorherigen.
- tiktokData: privacyOption PUBLIC_TO_EVERYONE, **isAigc true** (immer als KI markieren), `title` = Beschreibung (Pflicht).
- Beschreibung: Frage + 1 Satz + Frage an die Zuschauer + 3–5 genaue Hashtags, **kein #fyp**.

## Regeln des Besitzers
- Posts, die nicht von uns sind (seit 02.12.), **nie ändern oder löschen**, ohne zu fragen.
- Nur fragen bei Geld, Konten/Passwörtern oder Unumkehrbarem. Kein Geld ausgeben, keine Abos.
- Nichts posten, was nicht geprüft ist. Jede Zahl und jede richtige Antwort aus seriöser Quelle.
  Keine geschützten Figuren, Logos, Marken, Songs oder echten Personen.
- Nach jedem Arbeitsschritt kurz melden, was fertig ist.

## Formate (`content/stories.json`, Renderer `pipeline/make_story.py`)
- **Knaller**: „Was passiert mit dir, wenn …“ – Zeitleiste (SEKUNDE 1 → MINUTE 1 → TAG 1 → JAHRE SPÄTER),
  echte Zahlen, Schnitt bei jedem Satz, BOOM mit Blitz und Wackeln, Ende mit einer Frage, kein Folge-Abspann.
- **Würdest du das überleben? Teil N**: Auflösung von Teil N-1 (`reveal`, `correct`) → Wissen dahinter
  → „Neue Situation“ → Karten A/B/C → `countdown` → „Schreib deine Antwort in die Kommentare. Die Auflösung
  kommt in Teil N+1. Folg mir, damit du sie nicht verpasst.“
- Beat-Felder: `say`, `scene` (sky, sea, storm, cabin, underwater, beach, forest, space, earth, danger, quiz),
  `actors` [[emoji, x, y, size, anim]], `big`/`sub`/`big_color`/`big_size`, `tag`/`tag_bg`, `boom`, `hot`,
  `hot_red`, `tts` ({"28 Meter": "achtundzwanzig Meter"}, nur Stimme), `cards`/`card_in`/`reveal`/`correct`/`cta`, `countdown`.
- Script-Felder: `hook` (3 Zeilen, Sekunde 0, wird automatisch auf Breite skaliert), `hook_emoji`
  (großes 3D-Emoji im Hook; sonst erstes Darsteller-Emoji). Hook = die neue Situation zuspitzen
  („Teil 5: FETTBRAND! / Ein falscher Griff / und es knallt.“), nicht „Teil 5: Würdest du …“.
- Look: 3D-Emojis aus `assets/fluent3d` (Microsoft Fluent Emoji, MIT), Lichtkegel hinter dem
  Hauptdarsteller, Partikel je Szene, Farbanhebung, Knall + Wackeln in Sekunde 0 (ohne Blitz, weil
  Bild 1 das Vorschaubild ist).
- Wichtiges nicht ganz oben (TikTok-Leiste, y < 250) und nicht unten rechts (Buttons).

## Stimme
- Standard `TTS_ENGINE=qwen`: Qwen3-TTS 1.7B Base (Apache-2.0, lokal, kostenlos), klont die feste Kanalstimme
  `pipeline/voice/stimme.wav` (+ `.txt` = Wortlaut). Mehrere Beats (bis ~380 Zeichen) werden am Stück gesprochen
  und an den Sprechpausen geschnitten → natürlicher Fluss. Mikrofon-Klang (EQ, Kompressor, leichter Raum).
  Jede Aufnahme wird per Whisper nachgehört, schlechte neu gewürfelt. venv: `pipeline/setup_qwen.sh`.
- Texte in gesprochener Sprache schreiben („Klingt erstmal harmlos, oder?“, „gab's“, „kriegst“).
- Alternativen: `TTS_ENGINE=chatterbox` (setup_chatterbox.sh), `TTS_ENGINE=piper` (alt).

## Moderator Nick
Nick (CC0-Figur, `blender/host.py`) spricht in Beats mit `"host": true` direkt in die Kamera, sonst läuft
die 3D-Welt. Standard für neue Videos: **erster gesprochener Beat nach dem Hook** (Frage stellen, z. B.
„Was passiert eigentlich mit dir, wenn …?“) und **CTA-Beat am Schluss** bekommen `"host": true`.
Kostet ca. 10 s Rendern pro Nick-Bild (15 Bilder/s). Lippen: `pipeline/lipsync.py`, Renderer
`blender/host_clip.py` (Welt-Standplätze in SPOTS). Nur in Welten mit SPOTS-Eintrag (kitchen, bedroom) –
bedroom-Platz vor erstem Einsatz mit einem Einzelbild prüfen.

- Details (13.12.): Körper mit Subdivision, Poren stärker, Bartschatten (Vertex-Maske „stubble“ um Kinn/Oberlippe), Haar-Normal-Map + Gegenlicht.
  Nick wird in 810x1440 gerendert (`host_res`, `host_samples` im Skript änderbar), ca. 20 s/Bild; Welt-Bilder werden dafür hochskaliert.

## Musik
Musik liegt deutlich unter der Stimme: Pegel 0.3, unter Sprache zusätzlich −70 % (make_story.py). Nicht wieder lauter machen (Wunsch Besitzer 11.12.).

## Ablauf pro Video
1. Quellen prüfen (WebSearch), Skript schreiben (ca. 170–230 Wörter).
2. `HF_HUB_DISABLE_XET=1 python3 pipeline/make_story.py <id>` (ca. 3–8 Minuten).
3. `python3 pipeline/check_video.py output/<id>.mp4 <id>`: über 60 s, ca. −14 LUFS, keine schwarzen
   Stellen, Transkript stimmt mit dem Skript überein. Dazu Einzelbilder ansehen.
4. Nach `media/` kopieren, committen, pushen, raw-URL prüfen (`curl -sI`).
5. In Metricool einplanen (nur TikTok, isAigc true).

## Stand der Serie
| Teil | Situation | Richtig | Quelle |
|---|---|---|---|
| 1 | Notwasserung: wann Schwimmweste aufblasen? | B (erst draußen) | FAA/NTSB (Hudson 2009), Flug 961 (1996) |
| 2 | Rippströmung | B (parallel zum Strand) | NOAA / National Weather Service |
| 3 | Grizzly greift an | C (flach auf den Bauch, Hände in den Nacken; Schwarzbär: wehren) | US National Park Service |
| 4 | Erdbeben in der Küche | C (unter stabilen Tisch, festhalten; Türrahmen ist ein Mythos, nicht rausrennen) | Great ShakeOut / USGS |
| 5 | Fettbrand in der Pfanne | B (Herd aus, Metalldeckel drauf, abkühlen lassen; nie Wasser) | Bayerisches Innenministerium / Feuerwehr |
| 6 | Gasgeruch in der Wohnung | B (keine Schalter/Klingel, Fenster auf, raus, draußen 112 bzw. Gasnetzbetreiber) | Stadtwerke/Netzbetreiber-Merkblätter, Feuerwehr |
| 7 | Kumpel verschluckt sich, keine Luft | B (5 kräftige Schläge zwischen die Schulterblätter, dann Heimlich-Griff, 112) | ERC-Leitlinien, DRK |
| 8 | Mitbewohner hängt am Strom (Wasserkocher) | A (erst Strom aus: Stecker/Sicherung; nicht anfassen, kein Wasser) | DGUV / DRK |
| 9 | 3 Uhr nachts Kopfweh/Schwindel, Gastherme läuft (Kohlenmonoxid) | B (Fenster auf, alle raus, draußen 112) | BfR / co-macht-ko.de |
| 10 | Kochendes Nudelwasser auf der Hand | C (kühles Leitungswasser, kein Eis; keine Butter/Mehl) | DRK / Stiftung Gesundheitswissen |
| 11 | Nasenbluten hört nicht auf | B (Kopf nach vorn, weichen Teil der Nase 10–15 Min. zudrücken) | gesundheitsinformation.de (IQWiG) |
| 12 | Kumpel krampft (Krampfanfall) | A (Gefährliches wegräumen, nicht festhalten, Uhr im Blick) | DRK |
| 13 | Vater atmet nicht (Herzstillstand) | B (112 rufen, fest drücken 100–120×/Min.) | Herzstiftung, DRK |
| 14 | Treppenhaus voller Rauch | C (Tür zu, Ritzen nass abdichten, 112, ans Fenster) | DFV/vfdb, Berliner Feuerwehr |
| 15 | Kumpel bewusstlos nach Alkohol | A (Stabile Seitenlage, 112, nicht allein lassen) | Spektrum, AOK, Thieme |
| 16 | Freund mit Nussallergie (Anaphylaxie) | C (112, Adrenalin-Pen, bei Atemnot aufrecht sitzen) | Allergieinformationsdienst, Barmer |
| 17 | Opa redet verwaschen (Schlaganfall) | B (Lächeln, Arme hoch, Satz nachsprechen → 112, FAST-Test) | Schlaganfall-Hilfe |
| 18 | Mitbewohner mit Diabetes zittert, wach (Unterzucker) | A (Traubenzucker oder Saft geben, wenn wach und schluckt; sonst 112) | DRK, diabinfo, Malteser |
| 19 | Messer rutscht ab, starke Blutung an der Hand | C (sauberes Tuch drauf, fest drücken, bei starker Blutung 112) | DRK |
| 20 | Backofenreiniger spritzt ins Auge (Verätzung) | B (10–15 Minuten unter fließendem Wasser spülen, dann Arzt/112) | gesund.bund.de, DRK, Augenärzte (BVA) |
| 21 | Kleiner Bruder trinkt Abflussreiniger (Vergiftung/Verätzung) | A (Giftnotruf oder 112, Packung holen; kein Erbrechen, keine Milch) | gesund.bund.de, DRK, BfR |
| 22 | Kumpel hat einen Asthmaanfall, Lippen blau | C (aufrecht hinsetzen, sein Spray geben, 112) | Johanniter, Malteser, Atemwegsliga |
| 23 | Mitbewohnerin kippt nach heißer Dusche um (Ohnmacht) | B (ansprechen, Atmung prüfen, Beine hoch) | AOK, DRK, ADAC |
| 24 | Kumpel schlägt Kopf auf Glatteis auf (Gehirnerschütterung) | A (Warnzeichen → sofort 112) | gesund.bund.de |
| 25 | Powerbank qualmt im Bett (Akkubrand) | B (Abstand, nicht anfassen, raus, 112) | rauchmelder-lebensretter, LFV Sachsen, FFW München |
| 26 | Kumpel verliert Schneidezahn mit Wurzel (Zahnunfall) | C (nur an der Krone, nicht reinigen, H-Milch/Rettungsbox, Zahnarzt) | zahn.de |
| 27 | Mitbewohner nach selbst gesammelten Pilzen mit Krämpfen (Pilzvergiftung) | A (112/Giftnotruf, Reste aufheben, alle warnen; keine Milch, kein Erbrechen) | DGfM, BfR (idw) |
| 28 | Kleine Schwester hat eine Knopfzelle verschluckt | C (112/Kinderklinik, nichts essen; kein Erbrechen, nicht abwarten) | gesund.bund.de, BfR, UKR |
| 29 | Fingerkuppe beim Gemüseschneiden abgetrennt | A (abdrücken, 112, Stück trocken in Beutel, Beutel in Eiswasser; nie direkt auf Eis) | DRK, gesund.bund.de |
| 30 | Nachts Herzrasen, Kribbeln, Todesangst (Panikattacke/Hyperventilation) | B (langsame Bauchatmung, länger aus als ein; Druck in der Brust oder im Zweifel 112; Tüte nicht empfohlen) | Uniklinik Freiburg, TK, Malteser |
| 31 | Kumpel nach Wespenstich mit Schwellung und Atemnot (Anaphylaxie) | C (112, eigenes Adrenalin-Set nutzen, bei Atemnot aufrecht sitzen) | gesundheitsinformation.de, gesund.bund.de |
| 32 | Shisha-Abend, alle Kopfweh (Kohlenmonoxid) | A | BÄK-Patienteninfo CO, Deutscher Feuerwehrverband |

Eingeplant (TikTok 20:00): 4.12 Teil 1, 5.12 Knaller Erde, 6.12 Teil 2, 7.12 Knaller Weltall, 8.12 Teil 3,
9.12 Knaller Sonne, 10.12 Teil 4; 20:30 (18:30 liegt ein Alltag-Video): 11.12 Knaller Schlaf, 12.12 Teil 5.
Fotorealistisch (Blender) ab 11.12. 13.12 Knaller Bettruhe (DLR-Studie, Schlafzimmer-Welt), 14.12 Teil 6 (Gas, Küchen-Welt).
15.12 Knaller Wasser (Küche, id 460326333). 16.12 Teil 7 (Auflösung Gas + Verschlucken, id 460401590). 17.12 Knaller Kaffee (Küche, Stimme D, neu geschnitten Hook zuerst, id 467150811). 18.12 Teil 8 (Auflösung Verschlucken + Strom, erstmals mit Nick, neu geschnitten: Situation zuerst, Auflösung Teil 7 am Ende, id 468265375). 19.12 Knaller Salz (Küche, mit Nick, neu geschnitten Hook zuerst, id 469826707). 20.12 Teil 9 (Kohlenmonoxid nachts, Schlafzimmer, Hook zuerst, löst Strom auf, id 467005893). 21.12. Knaller 30 Tage keine Zahnbürste (Schlafzimmer, neues Format „X Tage“, id 472849127). 22.12. Teil 10 Verbrennung (Küche, löst CO mit B, id 474387641). 23.12. Knaller 14 Tage ohne Handy-Internet (id 474187705). 24.12. Teil 11 Nasenbluten (Schlafzimmer, löst Verbrennung mit C, id 474820404). Nächstes Überleben: Teil 12 löst Nasenbluten mit B auf.

Ideen Überleben: Erdbeben (unter stabilen Tisch, nicht Türrahmen), Wohnungsbrand (kriechen),
Treibsand (zurücklehnen, langsam), Eis eingebrochen, im Wald verlaufen (bleib stehen), Wüste ohne Wasser.
Ideen Knaller: Weltall ohne Raumanzug, Sonne verschwindet (8 Minuten Lichtlaufzeit), Mond verschwindet,
Sturz in ein Schwarzes Loch, 11 Tage ohne Schlaf.

## Auswertung
Trend-Check 12.12.: keine belastbaren öffentlichen Zahlen zu Formaten auf TikTok DE. Belegt: Jugendliche schauen v. a. passiv (JIM 2026), viel Fake News -> sichtbare seriöse Quellen + Serienformat + Kommentar-Frage beibehalten.

Wöchentlich: Metricool `getAnalyticsDataByMetrics` (TKPO02, 05, 06, 07, 08, 09, 10, 15) und die
Follower-Zahl. Themen mit den meisten Aufrufen, Kommentaren und Shares weiterführen.

### Woche 21.–28.12. (Stratege 28.12.)
- Metricool zeigt weiterhin **kein Video nach dem 09.12.** (letztes: Finger schrumpelig, 503 Aufrufe/30 Likes).
  Laut POSTEN.md sollten seit 18.12. täglich Videos von Hand gepostet werden – entweder ist noch nichts
  hochgeladen, oder Metricool sieht von Hand gepostete Videos nicht. Besitzer gefragt.
- Aufrufe der letzten 30 Tage (nach Veröffentlichungstag, 28.11.–28.12.): ca. 6.800. Follower laut letztem Stand: 1.
- Abstand zum Ziel: ca. 9.999 Follower, ca. 93.200 Aufrufe in 30 Tagen.
- Keine Entscheidung: keine neuen Daten, keine Gruppe mit 3 neuen Videos.

### Woche 07.–14.12. (Stratege 14.12.)
- **Seit 10.12. scheitert jeder TikTok-Post in Metricool: "You have reached your Metricool account limit."**
  Betroffen u. a. Sonne (9.12.), Teil 4 (10.12.), Schlaf (11.12.), Teil 5 (12.12.), Bettruhe (13.12.)
  und die 18:30-Posts des Besitzers. Letztes veröffentlichtes Video: Finger schrumpelig 9.12.
- Veröffentlicht 07.–09.12.: Umluft 221 Aufrufe/11 Likes, Weltall 37/0, Flugzeugfenster 233/4,
  Teil 3 195/5, Finger 478/28. Kommentare 0, Shares fast 0.
- Follower: 1. Aufrufe der letzten 30 Tage (nach Veröffentlichungstag) ca. 9.300.
- Abstand zum Ziel: 9.999 Follower, ca. 90.700 Aufrufe in 30 Tagen.
- Keine Format-Entscheidung möglich (zu wenige veröffentlichte Videos pro Gruppe). Erst muss das
  Veröffentlichen wieder laufen.

### Woche 30.11.–07.12.
- Fast jedes Video landet bei ca. 220–300 Aufrufen, 0 Kommentare, 0 Shares.
- Bestes Video: Rauchmelder (Alltag) 701 Aufrufe, 48 Likes; Flamingo 444.
- Teil 1 (Flugzeug) 228 Aufrufe / 5 Likes, Knaller Erde 217 / 5.
- Folge: mehr Alltagsnähe (eigene Küche, eigener Körper) statt Weltall/Katastrophe.
  Teil 5 = Fettbrand, Knaller 11.12. = Schlafentzug.

## 3D-Welten (neu, ab Teil 5)
- `world/<welt>.html` (three.js, lokal in `world/lib`, MIT) wird von `world/shoot.js` headless gerendert
  (Chromium + Software-WebGL, ca. 0,5 s pro Bild, ca. 20–30 min pro Video).
- Script-Felder: `world` ("kitchen.html"), `hook_shot`/`hook_ev` (Einstellung für Sekunde 0–2,2 = Vorschaubild).
  Je Beat: `shot` (Kameraeinstellung der Welt) und `ev` ({Ereignis: Start-Versatz | [Start, Ende]}).
- Küche: Shots wide, table, door, shelf, stove, hood, guy, run. Ereignisse quake, under, run, turn,
  sizzle, fire, smoke, scared, lid, water.
- Texte, Karten, Countdown, Untertitel kommen weiter aus `make_story.py` als Ebene darüber.

## Fotorealistisch (Blender/Cycles, ab Teil 5)
- `world: "blender:kitchen"` → `blender/render_world.py` rendert `blender/kitchen.py` (Ich-Perspektive, keine
  Menschen) mit Cycles: 540x960, 16 Samples + OpenImageDenoise, 15 Bilder/s (ca. 8–10 s pro Bild, ca. 2–3 h pro
  Video), danach ffmpeg minterpolate auf 30 Bilder/s und Hochskalierung auf 1080x1920.
- Zwischenbilder liegen in `output/_tmp_<id>/frames_bl` (Abbruch → erneut starten setzt fort; bei geändertem
  Skript den Ordner löschen).
- Bausteine in `blender/common.py`: prozedurale Materialien (Holz, Fliesen, Stein, Stahl, Glas, Lack),
  volumetrisches Feuer und Rauch, Zeitleiste. Shots/Ereignisse wie in der three.js-Küche.
- Lange Renders über Nacht laufen lassen (geplanter Durchlauf startet sie früh genug vor dem Posttermin).

## Monatsplan 22.12.2026–20.01.2027 (Auftrag 17.12.: „Mach alles für den nächsten Monat“)
Abwechselnd Überleben (gerade Tage im Dez. / ungerade im Jan.) und Knaller, jeweils 20:00 (20:30, falls um 18:30 ein Besitzer-Post liegt).
Render-Warteschlange: content/render_queue.txt (Schleife /tmp/claude-0/queue.sh, done-Marker /tmp/claude-0/done_<id>). Nach jedem fertigen Video: prüfen → media/ → einplanen.

| Datum | Video | Stand |
|---|---|---|
| 21.12. | Knaller 30 Tage keine Zahnbürste | eingeplant (472849127) |
| 22.12. | Teil 10 Verbrennung (löst CO: B) | eingeplant (id 474387641) |
| 23.12. | Knaller 14 Tage ohne Handy-Internet | eingeplant (id 474187705) |
| 24.12. | Teil 11 Nasenbluten (löst 10: C) | eingeplant (id 474820404) |
| 25.12. | Knaller 30 Tage kein Zucker | Warteschlange |
| 26.12. | Teil 12 Krampfanfall (löst 11: B) | Warteschlange |
| 27.12. | Knaller Schimmel | Warteschlange |
| 28.12. | Teil 13 Herzstillstand (löst 12: A) | Warteschlange |
| 29.12. | Knaller Handy im Bett (Mythos-Check) | Warteschlange |
| 30.12. | Teil 14 Rauch im Treppenhaus (löst 13: B) | Warteschlange |
| 31.12. | Knaller Böller & Gehör | Warteschlange |
| 01.01. | Teil 15 Bewusstlos nach Alkohol (löst 14: C) | Warteschlange |
| 02.01. | Knaller Kater-Mythen | Warteschlange |
| 03.01. | Teil 16 Nussallergie (löst 15: A) | Warteschlange |
| 04.01. | Knaller 30 Tage kein Alkohol | Warteschlange |
| 05.01. | Teil 17 Schlaganfall/FAST (löst 16: C) | Warteschlange |
| 06.01. | Knaller Energydrink | Warteschlange |
| 07.01. | Teil 18 Unterzucker (löst 17: B) | Warteschlange |
| 08.01. | Knaller 30 Tage kalt duschen | Warteschlange |
| 09.01. | Teil 19 Starke Blutung (löst 18: A) | Warteschlange |
| 10.01. | Knaller Lüften/CO2 | Warteschlange |
| 11.01. | Teil 20 Reiniger im Auge (löst 19: C) | Warteschlange |
| 12.01. | Knaller Niesen unterdrücken | Warteschlange |
| 13.01. | Teil 21 Abflussreiniger getrunken (löst 20: B) | Warteschlange |
| 14.01. | Knaller Wattestäbchen | Warteschlange |
| 15.01. | Teil 22 Asthmaanfall (löst 21: A) | Warteschlange |
| 16.01. | Knaller 24 Stunden wach | Warteschlange |
| 17.01. | Teil 23 Ohnmacht (löst 22: C) | Warteschlange |
| 18.01. | Knaller Fingerknacken | Warteschlange |
| 19.01. | Teil 24 Kopf auf Glatteis (löst 23: B) | Warteschlange |
| 20.01. | Knaller 10.000 Schritte | Warteschlange |

Teil 25 muss Teil 24 mit A auflösen (Warnzeichen nach Kopfverletzung → 112; gesund.bund.de).

## Stand 18.12.: Posten von Hand
Metricool-Limit: seit 10.12. schlagen alle TikTok-Posts fehl. Besitzer bucht Starter erst, wenn Profit da ist. Bis dahin: jedes fertige, geprüfte Video in POSTEN.md anhängen (Datum, Raw-Link, Text); Besitzer postet von Hand um 20:00. Reihenfolge ab Teil 4 (18.12.), Teil 11 am 01.01.
