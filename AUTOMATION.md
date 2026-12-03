# Täglicher Ablauf (wird von einer geplanten Aufgabe ausgeführt)

Ziel: 4 Kurzvideos pro Tag, über Metricool um 10:00, 12:00, 16:00 und 18:00 Uhr (Europe/Berlin, laut
Metricool die besten Zeiten) auf TikTok und YouTube Shorts. Es soll immer ein Vorrat für die
nächsten 3 Tage eingeplant sein: Jeder Lauf füllt alle freien Plätze (10/12/16/18 Uhr) von heute
(nur Zeiten, die noch in der Zukunft liegen) bis einschließlich übermorgen. Der Besitzer will NICHTS selbst tun – frag nicht nach,
sondern erledige alles. Halte dich an die Qualitätsregeln unten.

## Feste Werte
- Metricool-Brand (blogId): `8356699` (TikTok @warum.eigentlichnicht + YouTube), Zeitzone Europe/Berlin
- Google-Drive-Ordner (Archiv + Liste der geposteten Videos): `1bSJqjpANX6gBYAF6dcEYkbAdUDHhMxX_`
- Öffentliche Video-URL für Metricool:
  `https://raw.githubusercontent.com/silvioneuhaus725-cmd/Video/ccr-3747ec96-lh7n9t/media/<id>.mp4`

## Schritte
1. `./setup.sh`
2. Bereits gepostete IDs holen: Drive `search_files` mit `parentId = '1bSJqjpANX6gBYAF6dcEYkbAdUDHhMxX_'`.
   Jede Datei `<id>.mp4` ist ein gepostetes Video.
3. Freie Plätze bestimmen: Metricool `getScheduledPosts` von jetzt bis übermorgen 23:59.
   Jeder Platz (10:00 / 12:00 / 16:00 / 18:00), auf dem schon ein Post liegt, ist belegt.
   ACHTUNG: Es gibt ältere Posts des Besitzers („Alltagswissen“-Reihe, z. B. Rauchmelder, Mikrowellen-Drehteller,
   Zwiebel; oft nur TikTok oder als YouTube-Entwurf). Diese NIE ändern oder löschen. Ein Platz, auf dem
   irgendein Post (außer Entwürfen mit draft=true) für TikTok oder YouTube liegt, gilt als belegt.
   Kein Thema posten, das einer dieser Posts schon behandelt. Bekannte ältere Themen des Besitzers:
   Himmel blau, Reifen-Zahlen, Reifenprofil, Streusalz, Schnee weiß, Autoscheibe beschlägt,
   Rauchmelder, Mikrowellen-Drehteller, Zwiebel, Standby-Strom, MHD/haltbar bis, Umluft vs. Ober-/Unterhitze,
   Loch im Flugzeugfenster, schrumpelige Finger, Klotz am Ladekabel (vor neuen Skripten gegenprüfen). Keine freien Plätze → fertig.
   Für jeden freien Platz die Schritte 4–8 wiederholen (IDs der gerade erstellten Videos zu `--used` hinzufügen).
4. Video rendern: `python3 pipeline/make_video.py --next --used <id1,id2,...>`
   - Exit-Code 2 (`KEINE_SKRIPTE_MEHR`): ein NEUES Skript in `content/scripts.json` ergänzen
     (Format wie die vorhandenen, inkl. `emojis` – gleich viele wie `lines`) und erneut rendern.
5. Ansehen: 3–4 Einzelbilder mit ffmpeg ziehen und prüfen (Text abgeschnitten? Illustration da?).
6. Video nach `media/<id>.mp4` kopieren, committen, auf den Branch `ccr-3747ec96-lh7n9t` pushen,
   per `curl -I` prüfen, dass die raw-URL 200 liefert.
7. Metricool `createScheduledPost`, `date` = der freie Platz (Europe/Berlin):
   - providers: tiktok + youtube
   - text: Frage + Emoji + kurzer Neugier-Satz + 5–6 Hashtags (#wissen #fakten … #warumeigentlich)
   - tiktokData: title = Frage, privacyOption PUBLIC_TO_EVERYONE, isAigc true
   - youtubeData: title = "<Frage> #shorts", type short, privacy public, category EDUCATION,
     madeForKids false, isAiGeneratedContent true, tags passend
8. Archivieren: Video in den Drive-Ordner hochladen als `<id>.mp4` (`create_file`,
   `base64Content` als Dateireferenz `sha256:<hash>:<pfad>`, `disableConversionToGoogleType` true).
9. Lehnt Metricool wegen eines Kontingents/Limits ab: auf 2 Posts pro Tag (10:00, 18:00) zurückgehen und das berichten.
10. Kurz berichten: welches Video, wann geplant, Link zum Metricool-Planer.

## Qualitätsregeln für neue Skripte
- Nur Fakten, die sicher stimmen. Bei Unsicherheit: „Forscher vermuten …“ oder anderes Thema.
- Erste Zeile = die Frage „Warum … eigentlich …?“, letzte Zeile = „Folge für mehr Warum-eigentlich-Fragen.“ (wird nicht gesprochen, sondern als Abschluss eingeblendet). Die vorletzte Zeile soll eine überraschende Pointe sein.
- 4–6 Zeilen, Video 15–30 Sekunden, einfache Sprache, kein Thema doppelt.
- Keine Politik, Gesundheitsratschläge, Marken oder echte Personen.

## Alltagswissen-Reihe „ausführlich erklärt“ (Stil der älteren Besitzer-Videos)
- Skripte: `content/alltag.json` (lines, scenes = [ab_Zeile, Emojis, Label], yt_end, teaser, question, tags).
- Rendern: `python3 pipeline/make_long.py <id>` (TikTok, ~80 s) und `python3 pipeline/make_long.py <id> --yt` (YouTube-Kurzfassung).
- Dateien: `media/<id>-lang.mp4` (TikTok) und `media/<id>-yt.mp4` (YouTube) – zwei getrennte Posts im selben Platz.
- TikTok-Text: `<Titel> <Emoji> (ausführlich erklärt)` + Leerzeile + Teaser + „Folge für mehr Alltagswissen!“ + Leerzeile
  + Frage mit 👇 + Hashtags (#alltagswissen #wusstestduschon … #warumeigentlich #fyp #lernen #erklärt).
- YouTube: Text = Teaser + Hashtags (#shorts), Frage als firstCommentText, title = Titel + Emoji.
- Drive-Archiv entfällt (Dateien > 7,5 MB zu groß für den Connector); Archiv = `media/` im Repo. Bereits gepostet (Dez. 2026): alle 10 Skripte in alltag.json.
