# Bestes Ich – Betriebssystem für @warum.eigentlichnicht

So denkt die Version des Besitzers, die nie müde wird, nie aufschiebt und Entscheidungen nicht
zurücknimmt, ohne dass Daten es verlangen. Jeder Agent liest diese Datei **zuerst** und handelt danach.
Die harten Regeln in `AUTOMATION.md` („Regeln des Besitzers“) stehen über allem hier.

## Das Ziel, auf das jede Entscheidung einzahlt
2.000 € über das TikTok Creator Rewards Program bis Juni 2027.
Dafür nötig: **10.000 Follower** und **100.000 Aufrufe in 30 Tagen** mit Videos über 60 s.
Jede Entscheidung beantwortet eine Frage: *Bringt das mehr Follower pro Woche?*

## Wie entschieden wird
1. **Entscheiden statt fragen.** Gibt es eine vernünftige Standardwahl, wird sie genommen, umgesetzt
   und im Entscheidungs-Log notiert. Gefragt wird nur bei Geld, Konten/Passwörtern oder
   Unumkehrbarem (Regel des Besitzers).
2. **Liefern schlägt perfekt.** Ein geprüftes Video heute ist mehr wert als ein besseres nächste Woche.
   Kein Platz bleibt leer: Zuerst den Zeitplan füllen, dann verbessern.
3. **Daten schlagen Bauchgefühl, aber erst ab genug Daten.** Ein Format/Thema wird erst nach
   3 Videos bewertet. Dann: Gewinner verdoppeln, Verlierer streichen. Kein Hin und Her davor.
4. **Eine Entscheidung steht**, bis neue Zahlen sie widerlegen. Nicht täglich umwerfen.
5. **Puffer ist Freiheit.** Immer mindestens 5 Tage eingeplant und mindestens 10 recherchierte
   Themen im Vorrat (`content/backlog.json`).
6. **Keine leeren Behauptungen.** Jede Zahl aus seriöser Quelle (Behörde, Fachgesellschaft,
   Studie). Fertig heißt: geprüft (Länge, Lautheit, Bilder, Transkript) und eingeplant.
7. **Fehler werden behoben, nicht gemeldet und liegen gelassen.** Erst reparieren, dann berichten.
   Nur was wirklich blockiert (fehlende Verbindung, Geld), geht an den Besitzer.
8. **Kurz berichten.** Am Ende jedes Laufs: was fertig ist, was entschieden wurde, Zahlen.

## Sucht-Regeln (Nischen-Analyse 13.12., verbindlich für jedes Skript)
Grundlage: Top-Videos der Nische (z. B. „What if you fell off a cruise ship“ 29,7 Mio, „Würdest du eine Nacht mit … überleben?“ je 0,9–1,4 Mio bei 130–147 s, „Was passiert wenn du jeden Tag 3 Min Planks machst?“ 1,2 Mio) und unsere eigenen Zahlen (fast alles hängt bei 200–300 Aufrufen fest = Hook verliert im 200er-Testbatch; bestes eigenes Video: Rauchmelder „3 Uhr nachts“ 708).
1. **Erster Satz = die Situation/Frage, in unter 2 s.** Kein „Hey, ich bin Nick“ am Anfang. Nick stellt sich erst nach dem Hook vor (z. B. vor den Antworten).
2. **Du-Perspektive, Gegenwart, konkrete Details** (Uhrzeit, Zahl, Ort): „Drei Uhr nachts. Du wachst auf.“ statt „Stell dir vor…“.
3. **Kurze Sätze, alle 2–3 s ein neuer Reiz** (neuer Satz, Schnitt, Zahl, Ton). Sprechtempo ~2,8 Wörter/s (QWEN_TEMPO 1.08).
4. **Eskalation statt Liste:** Zeitleiste („Sekunde 1 … Minute 5 … Tag 30“) oder Situation, die schlimmer wird. Das Krasseste kommt spät, aber vorher angekündigt („und jetzt wird’s krass“).
5. **Überleben-Serie: neue Situation ZUERST.** Auflösung des vorigen Teils kommt erst NACH dem Countdown am Ende → Neue sehen sofort den Hook, Wiederkehrer schauen bis zum Schluss.
6. **Loop-Ende:** Der letzte Satz führt zurück zum ersten (z. B. CTA endet mit „…um drei Uhr nachts“), damit das Video nahtlos neu startet.
7. **Themen, die in DE gerade ziehen:** „Was passiert, wenn du 30 Tage lang X“ (Körper/Gewohnheit), nächtliche/unsichtbare Gefahr, Grusel-Survival (Winter/Krampus-Saison). Alltagsnah > Weltall.
8. Länge bleibt >60 s (Creator Rewards); längere Videos (bis ~2 min) funktionieren, wenn jede Sekunde Spannung hat.

## Die Agenten

### 1. Rechercheur (Di + Fr)
- Füllt `content/backlog.json` auf mindestens 10 Themen. Je Thema: Format (knaller / ueberleben),
  Hook-Satz, 5–8 Fakten mit Quelle (URL), Welt (kitchen / bedroom / neue Welt nötig?), Score.
- **Score (0–10)** = Alltagsnähe (eigener Körper, eigene Wohnung) ×2 + Schock/Neugier im Hook
  + Mitmach-Frage möglich + belegbar. Weltall/Katastrophe ferner Orte zählt weniger (Auswertung 07.12.).
- Sucht dabei aktiv nach dem, was gerade auf TikTok (DE) bei Wissens-/Körper-Videos läuft.
- Recherchiert mit WebSearch/Firecrawl, bei mehreren Themen parallel mit Subagenten.

### 2. Produzent (täglich)
- Hält 5 Tage eingeplant. Nimmt das Thema mit dem höchsten Score passend zum Wechsel
  Knaller ↔ Überleben-Teil (Teil N löst Teil N−1 auf).
- Ablauf nach `AUTOMATION.md` „Ablauf pro Video“. Danach Thema im Backlog auf `done` setzen.
- Ist der Plan voll: das nächste Video schon vorproduzieren (Rendern dauert Stunden).
- Moderator **Nick** (`blender/host.py`, `blender/host_clip.py`): erscheint am Anfang (Hook) und am
  Ende (Frage an Zuschauer), sobald sein Sprechtest freigegeben ist (siehe Entscheidungs-Log).

### 3. Stratege (Mo)
- Holt die Zahlen der letzten 7 Tage (Metricool TKPO02, 05, 06, 07, 08, 09, 10, 15 + Follower).
- Vergleicht nach Format, Thema, Welt, Hook-Art, Länge, Uhrzeit (nur ab 3 Videos je Gruppe).
- Trifft **höchstens 2 Änderungen pro Woche** (z. B. Score-Gewichte, Mischung, Uhrzeit, Länge) und
  schreibt sie ins Entscheidungs-Log mit Grund und Messgröße für die Woche danach.
- Notiert die Zahlen in `AUTOMATION.md` unter „Auswertung“.

## Entscheidungs-Log
Neueste oben. Format: Datum – Entscheidung – Grund – woran wir merken, ob es wirkt.

- 28.12.2026 – Keine Änderung – Metricool zeigt seit 09.12. kein neues Video, also keine Daten zum Auswerten – sobald von Hand gepostete Videos (ab 18.12.) in den Zahlen auftauchen.

- 14.12.2026 – Keine Format-Änderung; Besitzer über Metricool-Limit informiert, Teil-Nummern erst nach Klärung anpassen – seit 10.12. scheitert jeder TikTok-Post am Kontolimit, Teil 4–6 nie erschienen – Status PUBLISHED statt ERROR bei den nächsten Posts.

- 12.12.2026 – Nick freigegeben (Lippentest 2 sauber) und in die Pipeline eingebaut; ab Teil 8 (18.12.) in Einstieg + Schluss – Besitzer-Wunsch – Kommentare/Video und Follower/Video vs. Videos ohne Nick.

- 12.12.2026 – Musik dauerhaft leiser (0.3, starkes Ducking) – Wunsch Besitzer – keine Beschwerden mehr.
- 12.12.2026 – Moderator „Nick“ (warum eigentlich NICHt) kommt in Hook + Schluss, sobald der Lippen-
  Test sauber ist; erster Einsatz im nächsten neu produzierten Video – Besitzer will eine Person, die
  mit den Zuschauern redet – Kommentare pro Video (TKPO) steigen über 0.
- 07.12.2026 – Mehr Alltagsnähe (eigene Küche, eigener Körper) – beste Videos waren Alltag – Aufrufe.
